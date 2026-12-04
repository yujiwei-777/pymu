"""Return the waveform and spectrum of the first frame of an audio upload."""
import logging
from pathlib import Path

import numpy as np
import soundfile as sf
from flask import request
from flask_restx import Namespace, Resource, fields
from werkzeug.datastructures import FileStorage

logger = logging.getLogger(__name__)
CHUNK = 2048
AMPLITUDE_LIMIT = 4096
ALLOWED_EXTENSIONS = {'.wav', '.flac', '.ogg', '.mp3'}
MAX_AUDIO_SIZE = 50 * 1024 * 1024
WINDOW = np.hanning(CHUNK)
SPECTRUM_SCALE = np.iinfo(np.int16).max * CHUNK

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



def analyze_audio(stream):
    with sf.SoundFile(stream) as audio:
        channels = audio.channels
        rate = audio.samplerate
        duration = audio.frames / rate
        samples = audio.read(CHUNK, dtype='float32', always_2d=True)

    if not len(samples):
        raise ValueError('Empty audio')
    mono = samples.mean(axis=1)
    np.nan_to_num(mono, copy=False, nan=0.0)
    waveform = np.zeros(CHUNK)
    waveform[:len(mono)] = np.clip(mono, -1, 1) * AMPLITUDE_LIMIT
    spectrum = np.abs(np.fft.fft((waveform - waveform.mean()) * WINDOW)) / SPECTRUM_SCALE
    return {
        'sample_rate': rate,
        'channels': channels,
        'duration': round(duration, 2),
        'wave_data': waveform.tolist(),
        'spec_data': spectrum.tolist(),
    }


def failed_analysis(message):
    return {
        'success': False,
        'sample_rate': 0,
        'channels': 0,
        'duration': 0.0,
        'wave_data': [],
        'spec_data': [],
        'message': message,
    }


@audio_ns.route('/upload')
class AudioUpload(Resource):
    @audio_ns.expect(upload_parser)
    @audio_ns.marshal_with(analysis_response_model)
    def post(self):
        """Analyze a WAV, MP3, FLAC or OGG upload."""
        file = request.files.get('file')
        if not file or not file.filename:
            return failed_analysis('请选择音频文件')
        extension = Path(file.filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            return failed_analysis('仅支持 WAV、MP3、FLAC 或 OGG 文件')

        stream = file.stream
        if stream.seek(0, 2) > MAX_AUDIO_SIZE:
            return failed_analysis('音频文件不能超过 50 MB')
        stream.seek(0)

        try:
            result = analyze_audio(stream)
        except (OSError, RuntimeError, ValueError):
            logger.info('Could not decode audio upload with extension %s', extension)
            return failed_analysis('音频为空、已损坏或无法解码')
        return {'success': True, **result, 'message': f'分析成功（{extension[1:].upper()}）'}
