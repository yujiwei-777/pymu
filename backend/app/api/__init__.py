from flask_restx import Api
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from app.api.admin import api as admin_api
from app.api.ai_self_play import api as ai_self_play_api
from app.api.audio_analyzer import audio_ns
from app.api.audio_separate import audio_ns as audio_separate_ns
from app.api.auth import api as auth_api
from app.api.forum import api as forum_api
from app.api.items import api as items_api
from app.api.music_nn import nn_ns
from app.api.recommend import api as recommend_api
from app.api.user import api as user_api

api = Api(
    title='PyMu 音乐 API',
    version='1.0',
    description='音乐目录、协同过滤推荐、社区和音频处理',
    doc='/api/docs',
    authorizations={
        'Bearer Auth': {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': 'Bearer <token>',
        }
    },
)


@api.errorhandler(ExpiredSignatureError)
def expired_token(error):
    return {'message': 'Token has expired'}, 401


@api.errorhandler(InvalidTokenError)
@api.errorhandler(JWTExtendedException)
def invalid_token(error):
    return {'message': 'Invalid or missing token'}, 401


api.add_namespace(auth_api, path='/api/auth')
api.add_namespace(user_api, path='/api/user')
api.add_namespace(items_api, path='/api/items')
api.add_namespace(recommend_api, path='/api/recommend')
api.add_namespace(forum_api, path='/api/forum')
api.add_namespace(admin_api, path='/api/admin')
api.add_namespace(nn_ns, path='/api/music-nn')
api.add_namespace(audio_ns, path='/api/audio-analyzer')
api.add_namespace(ai_self_play_api, path='/api/ai-self-play')
api.add_namespace(audio_separate_ns, path='/api/audio-separate')
