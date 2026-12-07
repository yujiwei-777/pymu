"""HTTP endpoints for the local MDX23 queue."""
from pathlib import Path

from flask import current_app, request, send_from_directory, session, url_for
from flask_restx import Namespace, Resource

from app.services.separation import AUDIO_SUFFIXES, QueueFull

audio_ns = Namespace('audio-separate', description='MDX23 人声与伴奏分离')
MESSAGES = {
    'idle': '音频已上传，等待提交',
    'queued': '任务已排队，等待分离进程',
    'running': '音频分离中',
    'finished': '音频分离完成',
    'failed': '分离失败，请检查分离进程日志和模型配置',
}


def queue():
    return current_app.extensions['separation_queue']


def current_job_id():
    return request.args.get('job_id') or session.get('audio_separation_job')


def response(job=None, message=None, code=200, **data):
    if job is not None:
        status = job['status']
        message = message or MESSAGES[status]
        tasks = queue()
        data.update(job_id=job['id'], status=status, progress=tasks.progress(job),
                    queue_position=tasks.queue_position(job), can_retry=tasks.can_retry(job),
                    log=[message])
    return {'success': code < 400, 'data': {'code': code, 'msg': message, **data}}, code


@audio_ns.route('/upload')
class AudioUpload(Resource):
    def post(self):
        file = request.files.get('audio')
        suffix = Path(file.filename or '').suffix.lower() if file else ''
        if suffix not in AUDIO_SUFFIXES:
            return response(message='请选择受支持的音频文件', code=400)
        if not file.stream.read(1):
            return response(message='音频文件为空', code=400)
        file.stream.seek(0)
        tasks = queue()
        tasks.cleanup()
        try:
            job = tasks.store(file, suffix)
        except QueueFull:
            return response(message='任务数量已达上限，请稍后再试', code=429)
        session['audio_separation_job'] = job['id']
        return response(job, filename=job['filename'])


@audio_ns.route('/separate')
class AudioSeparate(Resource):
    def post(self):
        retry = request.args.get('retry') == '1'
        job = queue().submit(current_job_id(), retry=retry)
        if job is None:
            return response(message='请先上传音频文件', code=404)
        if retry and job['status'] == 'failed':
            return response(job, message='原始音频已不可用，请重新上传', code=409)
        return response(job)


@audio_ns.route('/status')
class AudioSeparateStatus(Resource):
    def get(self):
        job_id = current_job_id()
        if not job_id:
            return response(message='当前无分离任务', status='idle', progress=0)
        job = queue().get(job_id)
        return response(job) if job else response(message='未找到分离任务', code=404)


@audio_ns.route('/download')
class AudioDownload(Resource):
    def get(self):
        tasks = queue()
        job = tasks.get(current_job_id())
        if job is None:
            return response(message='未找到分离任务', code=404)
        if job['status'] != 'finished':
            return response(job, code=409)
        files = tasks.outputs(job['id'])
        links = [url_for('audio-separate_audio_play', job_id=job['id'], filename=name) for name in files]
        return response(job, files=files, file_links=links)


@audio_ns.route('/play/<job_id>/<path:filename>')
class AudioPlay(Resource):
    def get(self, job_id, filename):
        tasks = queue()
        job = tasks.get(job_id)
        if job is None or job['status'] != 'finished' or filename not in tasks.outputs(job_id):
            return response(message='音频文件不存在', code=404)
        return send_from_directory(tasks.output_dir(job_id), filename, conditional=True)
