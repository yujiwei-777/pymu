"""Run one MDX23 separation at a time with isolated upload and output directories."""
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock, Thread, Timer
from time import monotonic
from uuid import uuid4

from flask import request, send_from_directory, session, url_for
from flask_restx import Namespace, Resource

logger = logging.getLogger(__name__)
audio_ns = Namespace('audio-separate', description='MDX23 人声与伴奏分离')
MDX_DIR = Path(__file__).resolve().parents[1] / 'MDX23-v2-2.5-barbara'
AUDIO_SUFFIXES = {'.mp3', '.wav', '.flac', '.m4a', '.ogg', '.wma'}
MAX_JOBS = 16
JOB_TTL = 3600
RUN_TIMEOUT = 1800
PROGRESS = re.compile(r'([0-9]{1,3})%[|]')


@dataclass
class Job:
    id: str
    directory: Path
    source: Path
    filename: str
    status: str = 'idle'
    progress: int = 0
    files: list[str] = field(default_factory=list)
    updated: float = field(default_factory=monotonic)

    @property
    def output(self):
        return self.directory / 'output'


jobs = {}
jobs_lock = Lock()

STATUS_MESSAGES = {
    'idle': '音频已上传，等待分离',
    'running': '音频分离任务正在运行',
    'finished': '音频分离完成',
    'failed': '音频分离失败，请检查服务端模型和 FFmpeg 配置',
}


def prune_jobs():
    now = monotonic()
    expired = [
        job for job in jobs.values()
        if job.status != 'running' and now - job.updated >= JOB_TTL
    ]
    for job in expired:
        jobs.pop(job.id)
        shutil.rmtree(job.directory, ignore_errors=True)


def response(job=None, message=None, code=200, **data):
    if job:
        message = message or STATUS_MESSAGES[job.status]
        data.update(job_id=job.id, status=job.status, progress=job.progress, log=[message])
    return {'success': code < 400, 'data': {'code': code, 'msg': message, **data}}, code


def current_job():
    job_id = request.args.get('job_id') or session.get('audio_separation_job')
    prune_jobs()
    return jobs.get(job_id)


def run_job(job):
    args = [
        os.getenv('MDX_PYTHON') or sys.executable, '-u', 'inference.py',
        '--input_audio', str(job.source), '--output_folder', str(job.output),
        '--vocals_only', '--use_InstVoc', '--use_Kim_MelRoformer', '--use_BSRoformer',
    ]
    if os.getenv('MDX_CPU', '').lower() == 'true':
        args.append('--cpu')

    files = []
    logs = deque(maxlen=20)
    try:
        job.output.mkdir(exist_ok=True)
        env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
        with subprocess.Popen(
            args, cwd=MDX_DIR, env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
        ) as process:
            def stop():
                if process.poll() is None:
                    process.kill()

            timer = Timer(RUN_TIMEOUT, stop)
            timer.daemon = True
            timer.start()
            try:
                for line in process.stdout:
                    logs.append(line.strip())
                    if match := PROGRESS.search(line):
                        with jobs_lock:
                            job.progress = min(int(match.group(1)), 99)
                returncode = process.wait()
            finally:
                timer.cancel()
        if returncode == 0:
            files = sorted(
                path.name for path in job.output.iterdir()
                if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES
            )
        if not files:
            logger.error('MDX23 job %s failed (exit %s): %s', job.id, returncode, '\n'.join(logs))
    except OSError:
        logger.exception('Unable to run MDX23 job %s', job.id)
    finally:
        try:
            job.source.unlink(missing_ok=True)
        except OSError:
            logger.warning('Could not remove upload for MDX23 job %s', job.id)
        with jobs_lock:
            job.files = files
            job.status = 'finished' if files else 'failed'
            job.progress = 100 if files else 0
            job.updated = monotonic()


@audio_ns.route('/upload')
class AudioUpload(Resource):
    def post(self):
        file = request.files.get('audio')
        extension = Path(file.filename or '').suffix.lower() if file else ''
        if extension not in AUDIO_SUFFIXES:
            return response(message='请选择受支持的音频文件', code=400)
        if not file.stream.read(1):
            return response(message='音频文件为空', code=400)
        file.stream.seek(0)
        with jobs_lock:
            prune_jobs()
            if len(jobs) >= MAX_JOBS:
                return response(message='任务数量已达上限，请稍后再试', code=429)
            directory = Path(tempfile.mkdtemp(prefix='pymu-mdx-'))
            job = Job(uuid4().hex, directory, directory / f'audio{extension}', file.filename)
            try:
                file.save(job.source)
            except OSError:
                shutil.rmtree(directory, ignore_errors=True)
                logger.exception('Unable to store audio upload')
                return response(message='音频保存失败', code=500)
            jobs[job.id] = job
        session['audio_separation_job'] = job.id
        return response(job, filename=job.filename)


@audio_ns.route('/separate')
class AudioSeparate(Resource):
    def post(self):
        with jobs_lock:
            job = current_job()
            if job is None:
                return response(message='请先上传音频文件', code=404)
            if job.status != 'idle':
                return response(job)
            if any(other.status == 'running' for other in jobs.values()):
                return response(job, message='有分离任务正在运行，请稍后再试', code=409)
            job.status = 'running'
            try:
                Thread(target=run_job, args=(job,), daemon=True).start()
            except RuntimeError:
                job.status = 'idle'
                logger.exception('Unable to start MDX23 worker')
                return response(job, message='无法启动分离任务', code=500)
            return response(job)


@audio_ns.route('/status')
class AudioSeparateStatus(Resource):
    def get(self):
        with jobs_lock:
            job = current_job()
            if job is None:
                if request.args.get('job_id'):
                    return response(message='未找到分离任务', code=404)
                return response(message='当前无分离任务', status='idle', progress=0)
            return response(job)


@audio_ns.route('/download')
class AudioDownload(Resource):
    def get(self):
        with jobs_lock:
            job = current_job()
            if job is None:
                return response(message='未找到分离任务', code=404)
            if job.status != 'finished':
                return response(job, code=409)
            links = [
                url_for('audio-separate_audio_play', job_id=job.id, filename=name)
                for name in job.files
            ]
            return response(job, files=job.files, file_links=links)


@audio_ns.route('/play/<job_id>/<path:filename>')
class AudioPlay(Resource):
    def get(self, job_id, filename):
        with jobs_lock:
            prune_jobs()
            job = jobs.get(job_id)
            if not job or filename not in job.files:
                return response(message='音频文件不存在', code=404)
            return send_from_directory(job.output, filename, conditional=True)
