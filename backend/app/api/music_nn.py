"""Music classification, recommendations, and sample playback."""
import tempfile
from functools import wraps
from pathlib import Path

from flask import current_app, request, send_from_directory, url_for
from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields

from app.nn import ANNOTATIONS_FILE, AUDIO_DIR, MODEL_WEIGHT_PATH, class_mapping

nn_ns = Namespace('music-nn', description='音乐风格分类与推荐')
ALLOWED_EXTENSIONS = {'.wav', '.mp3', '.flac', '.ogg'}


def response(data=None, message='成功', status=200):
    return {'code': status, 'msg': message, 'data': data}, status


def needs_music(*, model=False, catalog=True):
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            if model and not MODEL_WEIGHT_PATH.is_file():
                return response(message='音乐分类模型尚未配置', status=503)
            if catalog and not (ANNOTATIONS_FILE.is_file() and AUDIO_DIR.is_dir()):
                return response(message='GTZAN 音乐目录或索引尚未配置', status=503)
            try:
                from app.nn import prediction
            except ImportError:
                return response(message='音乐推理依赖尚未安装', status=503)
            try:
                return handler(*args, prediction=prediction, **kwargs)
            except (OSError, RuntimeError):
                current_app.logger.exception('Music processing failed')
                return response(message='音频处理失败', status=500)
        return wrapped
    return decorate


def play_url(path):
    relative = Path(path).resolve().relative_to(AUDIO_DIR.resolve()).as_posix()
    return url_for('music-nn_music_play', relative_path=relative)


def with_play_urls(tracks):
    return [{**track, 'mp3Url': play_url(track['mp3Url'])} for track in tracks]


music_predict_model = nn_ns.model('MusicPredict', {
    'music_index': fields.Integer(
        required=True,
        description='风格索引（0–9）',
        min=0,
        max=9
    ),
    'sample_rate': fields.Integer(
        required=False,
        description='采样率',
        default=22050
    )
})

# 推荐接口入参模型
music_recommend_model = nn_ns.model('MusicRecommend', {
    'genre': fields.String(
        required=True,
        description='目标风格（如classical）'
    ),
    'limit': fields.Integer(
        required=False,
        description='推荐数量',
        default=5,
        min=1,
        max=20  # 限制最大推荐数量，避免性能问题
    )
})

# 新增：上传音频接口的响应模型（可选，用于接口文档美化）
upload_analyze_response = nn_ns.model('UploadAnalyzeResponse', {
    'code': fields.Integer(description='状态码'),
    'msg': fields.String(description='提示信息'),
    'data': fields.Nested(nn_ns.model('UploadAnalyzeData', {
        'style': fields.Nested(nn_ns.model('StyleInfo', {
            'name': fields.String(description='预测的风格名称'),
            'index': fields.Integer(description='风格索引'),
            'scores': fields.Raw(description='各风格的预测分值')
        }), required=True),
        'similar_songs': fields.List(fields.Raw, description='推荐的相似歌曲列表')
    }), required=True)
})

@nn_ns.route('/play/<path:relative_path>')
class MusicPlay(Resource):
    @jwt_required(optional=True)
    def get(self, relative_path):
        if Path(relative_path).suffix.lower() not in ALLOWED_EXTENSIONS:
            return response(message='音频文件不存在', status=404)
        return send_from_directory(AUDIO_DIR, relative_path, conditional=True)


@nn_ns.route('/predict')
class MusicPredict(Resource):
    @jwt_required(optional=True)
    @nn_ns.expect(music_predict_model, validate=True)
    @needs_music(model=True)
    def post(self, prediction):
        genre = nn_ns.payload['music_index']
        if not 0 <= genre < len(class_mapping):
            return response(message='风格索引超出范围', status=400)
        return response({
            'music_index': genre,
            'predict_genre': class_mapping[genre],
            'all_genres': class_mapping,
            'recommend_list': with_play_urls(prediction.net_predict_music(genre)),
        })


@nn_ns.route('/recommend')
class MusicRecommend(Resource):
    @jwt_required(optional=True)
    @nn_ns.expect(music_recommend_model, validate=True)
    @needs_music()
    def post(self, prediction):
        genre = nn_ns.payload['genre'].strip().lower()
        limit = nn_ns.payload.get('limit', 5)
        if genre not in class_mapping:
            return response(message='无效的音乐风格', status=400)
        index = class_mapping.index(genre)
        return response({
            'target_genre': genre,
            'target_genre_index': index,
            'limit': limit,
            'recommend_list': with_play_urls(prediction.net_recommend_genre(index, limit)),
        })


@nn_ns.route('/random')
class MusicRandomList(Resource):
    @jwt_required(optional=True)
    @needs_music()
    def get(self, prediction):
        return response(with_play_urls(prediction.net_music_list()))


@nn_ns.route('/single')
class MusicSingle(Resource):
    @jwt_required(optional=True)
    @needs_music()
    def get(self, prediction):
        if not prediction.available_tracks():
            return response(message='音乐目录中没有可播放文件', status=404)
        genre, path, index = prediction.get_music()
        return response({'music_index': index, 'genre': genre, 'music_url': play_url(path)})


@nn_ns.route('/list/<int:initial>')
class MusicListByIndex(Resource):
    @jwt_required(optional=True)
    @needs_music()
    def get(self, initial, prediction):
        if initial >= len(prediction.get_dataset()):
            return response(message='音乐索引超出范围', status=400)
        return response(with_play_urls(prediction.get_music_list([initial])))


@nn_ns.route('/upload-analyze')
class MusicUploadAnalyze(Resource):
    @jwt_required(optional=True)
    @nn_ns.response(200, '分析成功', upload_analyze_response)
    @needs_music(model=True, catalog=False)
    def post(self, prediction):
        file = request.files.get('audio_file')
        extension = Path(file.filename or '').suffix.lower() if file else ''
        if extension not in ALLOWED_EXTENSIONS:
            return response(message='请选择 WAV、MP3、FLAC 或 OGG 音频', status=400)
        limit = request.form.get('limit', '5')
        if not limit.isascii() or not limit.isdigit() or len(limit) > 2 or not 1 <= int(limit) <= 10:
            return response(message='推荐数量需在 1–10 之间', status=400)

        with tempfile.TemporaryDirectory(prefix='pymu-') as directory:
            path = Path(directory) / f'upload{extension}'
            file.save(path)
            try:
                feature = prediction.preprocess_uploaded_audio(str(path))
            except (EOFError, OSError, ValueError, RuntimeError):
                return response(message='音频无法解码，或采样片段没有足够的声音', status=400)
            name, index, scores = prediction.predict_uploaded_audio_style(feature)

        recommendations = []
        if ANNOTATIONS_FILE.is_file() and AUDIO_DIR.is_dir():
            recommendations = prediction.recommend_similar_by_style(index, int(limit))
        return response({
            'style': {'name': name, 'index': index, 'scores': scores},
            'similar_songs': with_play_urls(recommendations),
        }, '分析成功')
