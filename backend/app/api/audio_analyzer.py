import numpy as np
import librosa  # 新增：替代SoundFile处理MP3
import os
import json
import logging
from io import BytesIO
from scipy.fftpack import fft
import struct
from flask import request, send_file
from flask_restx import Namespace, Resource, fields
from werkzeug.datastructures import FileStorage
from pathlib import Path
from typing import Tuple, Optional

# -------------------------- 日志配置 --------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# -------------------------- 配置常量 --------------------------
CHUNK = 1024 * 2  # 每帧采样数
AMPLITUDE_LIMIT = 4096  # 波形幅值限制
ALLOWED_EXTENSIONS = {'wav', 'flac', 'ogg', 'mp3'}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

# -------------------------- 初始化Namespace --------------------------
audio_ns = Namespace(
    'audio-analyzer',
    description='音频文件频谱分析接口（支持多格式）'
)

# 定义API模型
upload_parser = audio_ns.parser()
upload_parser.add_argument('file', location='files', type=FileStorage, required=True,
                           help='音频文件（支持WAV/FLAC/OGG/MP3，最大50MB）')

analysis_response_model = audio_ns.model('AnalysisResponse', {
    'success': fields.Boolean(description='接口调用是否成功'),
    'wave_data': fields.List(fields.Float, description='音频波形时域数据（长度2048）'),
    'spec_data': fields.List(fields.Float, description='音频频谱频域数据（长度2048）'),
    'sample_rate': fields.Integer(description='音频采样率（Hz）'),
    'channels': fields.Integer(description='音频声道数'),
    'duration': fields.Float(description='音频时长（秒）'),
    'message': fields.String(description='接口返回提示信息')
})


# -------------------------- 核心分析类（修复后） --------------------------
class AudioSpectrumAnalyzer:
    def __init__(self):
        self.audio_data: Optional[np.ndarray] = None
        self.channels: int = 1
        self.rate: int = 44100
        self.duration: float = 0.0
        self.format: Optional[str] = None

    def allowed_file(self, filename: str) -> bool:
        """检查文件格式是否合法"""
        if not filename or '.' not in filename:
            return False
        return filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def load_audio_file(self, file_stream: BytesIO, filename: str) -> bool:
        """
        加载音频文件并解析参数（修复MP3支持）
        :param file_stream: 文件字节流
        :param filename: 文件名（用于判断格式）
        :return: 加载成功返回True，失败返回False
        """
        try:
            # 重置状态
            self.audio_data = None
            self.duration = 0.0

            # 获取文件扩展名
            file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

            # 核心修复：根据格式选择解析方式
            if file_ext == 'mp3':
                # 使用librosa解析MP3（支持字节流）
                file_stream.seek(0)
                self.audio_data, self.rate = librosa.load(file_stream, sr=None)
                self.format = 'MP3'
                self.duration = librosa.get_duration(y=self.audio_data, sr=self.rate)
                self.channels = 2 if self.audio_data.ndim > 1 else 1

                # 多声道转单声道
                if self.audio_data.ndim > 1:
                    self.audio_data = np.mean(self.audio_data, axis=1)

            elif file_ext == 'wav':
                # WAV文件使用wave库解析（更稳定）
                file_stream.seek(0)
                import wave
                with wave.open(file_stream, 'rb') as wf:
                    self.channels = wf.getnchannels()
                    self.rate = wf.getframerate()
                    frames = wf.getnframes()
                    self.duration = frames / self.rate
                    self.format = 'WAV'

                    # 读取音频数据
                    data = wf.readframes(frames)
                    sample_width = wf.getsampwidth()

                    # 解析二进制数据为数组
                    if sample_width == 2:  # 16位PCM
                        fmt = f"{len(data) // 2}h"
                        data_int = struct.unpack(fmt, data)
                    else:  # 8位PCM
                        fmt = f"{len(data)}B"
                        data_int = struct.unpack(fmt, data)
                        data_int = np.array(data_int) - 128  # 归一化到-128~127

                    self.audio_data = np.array(data_int, dtype=np.float32)

                    # 多声道转单声道
                    if self.channels > 1:
                        self.audio_data = self.audio_data.reshape(-1, self.channels).mean(axis=1)

            else:
                # FLAC/OGG使用librosa解析
                file_stream.seek(0)
                self.audio_data, self.rate = librosa.load(file_stream, sr=None)
                self.format = file_ext.upper()
                self.duration = librosa.get_duration(y=self.audio_data, sr=self.rate)
                self.channels = 2 if self.audio_data.ndim > 1 else 1

                # 多声道转单声道
                if self.audio_data.ndim > 1:
                    self.audio_data = np.mean(self.audio_data, axis=1)

            # 数据类型转换和归一化
            self.audio_data = self.audio_data.astype(np.float32)
            logger.info(
                f"音频加载成功 - 格式：{self.format}，采样率：{self.rate}，声道数：{self.channels}，时长：{self.duration:.2f}s")
            return True

        except Exception as e:
            logger.error(f"音频加载失败：{str(e)}")
            return False

    def analyze_audio(self) -> Tuple[Optional[list], Optional[list]]:
        """
        分析音频，返回波形和频谱数据
        :return: (wave_data, spec_data) 或 (None, None)
        """
        if self.audio_data is None or len(self.audio_data) == 0:
            logger.warning("无有效音频数据可分析")
            return None, None

        # 1. 处理时域波形数据
        wave_data = self.audio_data[:CHUNK]
        # 补0到CHUNK长度
        if len(wave_data) < CHUNK:
            wave_data = np.pad(wave_data, (0, CHUNK - len(wave_data)), mode='constant')
        # 幅值归一化
        wave_data = wave_data * AMPLITUDE_LIMIT
        wave_data = np.clip(wave_data, -AMPLITUDE_LIMIT, AMPLITUDE_LIMIT)
        wave_data = wave_data.tolist()

        # 2. 计算频域频谱数据（优化FFT计算）
        try:
            # 去直流分量 + 加窗（减少频谱泄漏）
            window = np.hanning(CHUNK)  # 汉宁窗
            wave_np = np.array(wave_data)
            wave_windowed = (wave_np - np.mean(wave_np)) * window
            # FFT计算
            yf = fft(wave_windowed)
            # 归一化频谱数据
            spec_data = np.abs(yf[:CHUNK]) / (np.iinfo(np.int16).max * CHUNK)
            spec_data = spec_data.tolist()
            return wave_data, spec_data
        except Exception as e:
            logger.error(f"频谱分析失败：{str(e)}")
            return None, None

    def reset(self):
        """重置分析器状态（释放资源）"""
        self.audio_data = None
        self.channels = 1
        self.rate = 44100
        self.duration = 0.0
        self.format = None


# -------------------------- API接口实现 --------------------------
@audio_ns.route('/upload')
class AudioUpload(Resource):
    @audio_ns.expect(upload_parser)
    @audio_ns.marshal_with(analysis_response_model)
    def post(self):
        """
        上传音频文件并返回频谱分析结果
        """
        # 1. 检查请求大小
        if request.content_length and request.content_length > MAX_CONTENT_LENGTH:
            logger.warning(
                f"文件过大 - 大小：{request.content_length / 1024 / 1024:.2f}MB，限制：{MAX_CONTENT_LENGTH / 1024 / 1024}MB")
            return {
                'success': False,
                'wave_data': [],
                'spec_data': [],
                'sample_rate': 0,
                'channels': 0,
                'duration': 0.0,
                'message': f'文件大小超过限制（最大{MAX_CONTENT_LENGTH / 1024 / 1024}MB）'
            }

        # 2. 检查文件是否存在
        if 'file' not in request.files:
            logger.warning("请求中无文件字段")
            return {
                'success': False,
                'wave_data': [],
                'spec_data': [],
                'sample_rate': 0,
                'channels': 0,
                'duration': 0.0,
                'message': '未上传文件'
            }

        file = request.files['file']
        # 3. 检查文件名
        if file.filename == '':
            logger.warning("文件名为空")
            return {
                'success': False,
                'wave_data': [],
                'spec_data': [],
                'sample_rate': 0,
                'channels': 0,
                'duration': 0.0,
                'message': '文件名不能为空'
            }

        # 4. 检查文件格式
        analyzer = AudioSpectrumAnalyzer()  # 初始化分析器
        if not analyzer.allowed_file(file.filename):
            logger.warning(f"文件格式不支持 - 文件名：{file.filename}，支持格式：{ALLOWED_EXTENSIONS}")
            return {
                'success': False,
                'wave_data': [],
                'spec_data': [],
                'sample_rate': 0,
                'channels': 0,
                'duration': 0.0,
                'message': f'仅支持{"、".join(ALLOWED_EXTENSIONS).upper()}格式文件'
            }

        # 5. 加载并分析音频
        try:
            filename = Path(file.filename).name
            # 读取文件流（避免多次读取）
            file_stream = BytesIO(file.read())

            if analyzer.load_audio_file(file_stream, filename):
                wave_data, spec_data = analyzer.analyze_audio()
                if wave_data and spec_data:
                    logger.info(f"音频分析成功 - 文件名：{filename}")
                    response = {
                        'success': True,
                        'wave_data': wave_data,
                        'spec_data': spec_data,
                        'sample_rate': analyzer.rate,
                        'channels': analyzer.channels,
                        'duration': round(analyzer.duration, 2),
                        'message': f'分析成功（格式：{analyzer.format}）'
                    }
                else:
                    response = {
                        'success': False,
                        'wave_data': [],
                        'spec_data': [],
                        'sample_rate': analyzer.rate,
                        'channels': analyzer.channels,
                        'duration': round(analyzer.duration, 2),
                        'message': '音频数据解析失败（无有效音频数据）'
                    }
            else:
                response = {
                    'success': False,
                    'wave_data': [],
                    'spec_data': [],
                    'sample_rate': 0,
                    'channels': 0,
                    'duration': 0.0,
                    'message': f'加载音频文件失败（不支持的格式或文件损坏）'
                }
        except Exception as e:
            logger.error(f"接口处理异常：{str(e)}")
            response = {
                'success': False,
                'wave_data': [],
                'spec_data': [],
                'sample_rate': 0,
                'channels': 0,
                'duration': 0.0,
                'message': f'接口处理异常：{str(e)}'
            }
        finally:
            # 重置分析器（释放资源）
            analyzer.reset()

        return response


# 初始化分析器实例（备用）
analyzer = AudioSpectrumAnalyzer()