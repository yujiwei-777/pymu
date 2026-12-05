import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')


def database_uri():
    if url := os.getenv('DATABASE_URL'):
        return url
    if host := os.getenv('DB_HOST'):
        return URL.create(
            'mysql+pymysql',
            username=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD'),
            host=host,
            port=int(os.getenv('DB_PORT', '3306')),
            database=os.getenv('DB_NAME', 'music_recommend'),
            query={'charset': 'utf8mb4'},
        )
    return URL.create('sqlite', database=str(BASE_DIR / 'pymu.sqlite3'))


class Config:
    HOST = os.getenv('FLASK_HOST', '127.0.0.1')
    PORT = int(os.getenv('FLASK_PORT', '5000'))
    SECRET_KEY = os.getenv('SECRET_KEY') or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}

    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY') or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_ERROR_MESSAGE_KEY = 'message'

    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', str(BASE_DIR / 'app/static/uploads'))
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 51 * 1024 * 1024))
    ALLOWED_EXTENSIONS = set(os.getenv('ALLOWED_EXTENSIONS', 'jpg,jpeg,png,gif,webp').split(','))
    CORS_ORIGINS = [origin.strip() for origin in os.getenv('CORS_ORIGINS', '*').split(',')]
    PER_PAGE = int(os.getenv('PER_PAGE', '20'))

    MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT', '')
    MINIO_ACCESS_KEY = os.getenv('MINIO_ACCESS_KEY', '')
    MINIO_SECRET_KEY = os.getenv('MINIO_SECRET_KEY', '')
    MINIO_BUCKET_NAME = os.getenv('MINIO_BUCKET_NAME', 'aboutlive-bucket')
    MINIO_MP3_BUCKET_NAME = os.getenv('MINIO_MP3_BUCKET_NAME', 'aboutlive-mp3-bucket')
    MINIO_WAV_BUCKET_PREFIX = os.getenv('MINIO_WAV_BUCKET_PREFIX', 'aboutlive-wav-bucket-')
    MINIO_SECURE = os.getenv('MINIO_SECURE', 'false').lower() == 'true'
    MINIO_PUBLIC_BASE = os.getenv('MINIO_PUBLIC_BASE', '')

    RESTX_MASK_SWAGGER = False
    RESTX_JSON = {'ensure_ascii': False}
    SEPARATION_ROOT = os.getenv('SEPARATION_ROOT', str(BASE_DIR / 'instance' / 'separation'))
    MDX_PYTHON = os.getenv('MDX_PYTHON')
    MDX_CPU = os.getenv('MDX_CPU', '').lower() == 'true'
    MDX_TIMEOUT = int(os.getenv('MDX_TIMEOUT', '1800'))


class DevelopmentConfig(Config):
    pass


class ProductionConfig(Config):
    pass


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
