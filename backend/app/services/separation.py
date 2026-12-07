"""SQLite-backed task state shared by the web process and a local worker."""
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from time import time
from uuid import uuid4

logger = logging.getLogger(__name__)
AUDIO_SUFFIXES = {'.mp3', '.wav', '.flac', '.m4a', '.ogg', '.wma'}
MDX_DIR = Path(__file__).resolve().parents[1] / 'MDX23-v2-2.5-barbara'
MAX_JOBS = 16
RETENTION_SECONDS = 3600
PROGRESS = re.compile(rb'([0-9]{1,3})%\|')


class QueueFull(Exception):
    pass


class SeparationQueue:
    def __init__(self, root, interpreter=None, cpu=False, timeout=1800):
        self.root = Path(root).resolve()
        self.interpreter = interpreter or sys.executable
        self.cpu = cpu
        self.timeout = timeout
        self.root.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, filename TEXT NOT NULL, suffix TEXT NOT NULL,
                    status TEXT NOT NULL, updated REAL NOT NULL
                )
            """)
            db.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS one_running_job
                ON jobs(status) WHERE status = 'running'
            """)

    def connect(self):
        db = sqlite3.connect(self.root / 'jobs.sqlite3', timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def get(self, job_id):
        with closing(self.connect()) as db:
            return db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()

    def store(self, upload, suffix):
        job_id = uuid4().hex
        target = self.root / job_id
        target.mkdir()
        try:
            upload.save(target / f'input{suffix}')
            with closing(self.connect()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                count = db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
                if count >= MAX_JOBS:
                    raise QueueFull()
                db.execute("INSERT INTO jobs VALUES (?, ?, ?, 'idle', ?)",
                           (job_id, upload.filename, suffix, time()))
        except (OSError, sqlite3.Error, QueueFull):
            shutil.rmtree(target, ignore_errors=True)
            raise
        return self.get(job_id)

    def submit(self, job_id, *, retry=False):
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if job is None:
                return None
            if job['status'] == 'idle' or (retry and self.can_retry(job)):
                db.execute("UPDATE jobs SET status = 'queued', updated = ? WHERE id = ?",
                           (time(), job_id))
                return db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return job

    def source_path(self, job):
        return self.root / job['id'] / f"input{job['suffix']}"

    def can_retry(self, job):
        return job['status'] == 'failed' and self.source_path(job).is_file()

    def queue_position(self, job):
        if job['status'] != 'queued':
            return None
        with closing(self.connect()) as db:
            ahead = db.execute("""
                SELECT COUNT(*) FROM jobs WHERE status = 'queued'
                  AND (updated < ? OR (updated = ? AND id < ?))
            """, (job['updated'], job['updated'], job['id'])).fetchone()[0]
        return ahead + 1

    def claim(self):
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute("SELECT 1 FROM jobs WHERE status = 'running'").fetchone():
                return None
            job = db.execute("""
                SELECT * FROM jobs WHERE status = 'queued' ORDER BY updated, id LIMIT 1
            """).fetchone()
            if job is not None:
                db.execute("UPDATE jobs SET status = 'running', updated = ? WHERE id = ?",
                           (time(), job['id']))
            return job

    def finish(self, job_id, status):
        with closing(self.connect()) as db, db:
            db.execute("UPDATE jobs SET status = ?, updated = ? WHERE id = ? AND status = 'running'",
                       (status, time(), job_id))

    def cleanup(self):
        now = time()
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute("""
                UPDATE jobs SET status = 'failed', updated = ?
                WHERE status = 'running' AND updated < ?
            """, (now, now - self.timeout - 60))
            expired = db.execute("""
                SELECT id FROM jobs WHERE status != 'running' AND updated < ?
            """, (now - RETENTION_SECONDS,)).fetchall()
            db.executemany('DELETE FROM jobs WHERE id = ?', ((job['id'],) for job in expired))
        for row in expired:
            shutil.rmtree(self.root / row['id'], ignore_errors=True)

    def output_dir(self, job_id):
        return self.root / job_id / 'output'

    def outputs(self, job_id):
        output = self.output_dir(job_id)
        if not output.is_dir():
            return []
        return sorted(file.name for file in output.iterdir()
                      if file.is_file() and file.suffix.lower() in AUDIO_SUFFIXES)

    def progress(self, job):
        if job['status'] == 'finished':
            return 100
        if job['status'] != 'running':
            return 0
        try:
            with (self.root / job['id'] / 'worker.log').open('rb') as log:
                size = log.seek(0, os.SEEK_END)
                log.seek(max(0, size - 8192))
                matches = PROGRESS.findall(log.read(8192))
        except OSError:
            return 0
        return min(int(matches[-1]), 99) if matches else 0

    def run_next(self):
        job = self.claim()
        if job is None:
            return False
        job_id = job['id']
        source = self.source_path(job)
        target = self.output_dir(job_id)
        command = [
            self.interpreter, '-u', 'inference.py',
            '--input_audio', str(source), '--output_folder', str(target),
            '--vocals_only', '--use_InstVoc', '--use_Kim_MelRoformer', '--use_BSRoformer',
        ]
        if self.cpu:
            command.append('--cpu')
        status = 'failed'
        try:
            if target.exists():
                shutil.rmtree(target)
            target.mkdir()
            with (self.root / job_id / 'worker.log').open('wb') as log:
                subprocess.run(command, cwd=MDX_DIR, stdout=log, stderr=subprocess.STDOUT,
                               env={**os.environ, 'PYTHONIOENCODING': 'utf-8'},
                               check=True, timeout=self.timeout)
            if self.outputs(job_id):
                status = 'finished'
            else:
                logger.warning('MDX23 job %s produced no audio output', job_id)
        except (OSError, subprocess.SubprocessError):
            logger.exception('MDX23 task %s failed', job_id)
        finally:
            self.finish(job_id, status)
            if status == 'finished':
                try:
                    source.unlink(missing_ok=True)
                except OSError:
                    logger.warning('Unable to remove input for task %s', job_id)
        return True
