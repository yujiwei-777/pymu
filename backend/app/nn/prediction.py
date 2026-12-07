import os
import random
from functools import lru_cache
from pathlib import Path
from threading import Lock

import librosa
import librosa.feature
import numpy as np
import torch
import torch.nn.functional as F

from app.nn import ANNOTATIONS_FILE, AUDIO_DIR, MODEL_WEIGHT_PATH, NUM_SAMPLES, SAMPLE_RATE, class_mapping
from app.nn.GTZANDataset import GTZANDataset
from app.nn.net import LightweightAlexNet

MFCC_DIM = 40
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
model_lock = Lock()


@lru_cache(maxsize=1)
def _load_model():
    model = LightweightAlexNet(num_classes=10, input_channels=1, mfcc_dim=MFCC_DIM)
    state_dict = torch.load(MODEL_WEIGHT_PATH, map_location='cpu', weights_only=True)
    state_dict = {name.removeprefix('module.'): weight for name, weight in state_dict.items()}
    model.load_state_dict(state_dict)
    return model.to(DEVICE).eval()


def get_model():
    with model_lock:
        return _load_model()


@lru_cache(maxsize=1)
def get_dataset():
    return GTZANDataset(
        annotations_file=ANNOTATIONS_FILE,
        audio_dir=AUDIO_DIR,
        transformation=librosa_mfcc,
        target_sample_rate=SAMPLE_RATE,
        num_samples=NUM_SAMPLES,
        device=DEVICE,
    )


@lru_cache(maxsize=1)
def available_tracks():
    dataset = get_dataset()
    tracks = {}
    for index in range(len(dataset)):
        label, path = dataset.metadata(index)
        if 0 <= label < len(class_mapping) and Path(path).is_file():
            tracks[index] = (label, path)
    return tracks


def librosa_mfcc(signal, sr=SAMPLE_RATE):
    """Extract normalized MFCCs with the checkpoint's expected input shape."""
    signal_np = signal.squeeze(0).cpu().numpy()

    # 核心修改2：调整hop_length，保证20秒音频的MFCC时间维度仍为216
    mfcc = librosa.feature.mfcc(
        y=signal_np,
        sr=sr,
        n_mfcc=MFCC_DIM,
        n_fft=1024,
        hop_length=2048,  # 从512改为2048，控制时间维度数量
        n_mels=40,
        fmin=0.0,
        fmax=sr / 2,
        htk=True
    )
    # 增强标准化：确保均值0，方差1
    mfcc_mean = np.mean(mfcc)
    mfcc_std = np.std(mfcc)
    mfcc = (mfcc - mfcc_mean) / (mfcc_std + 1e-8)  # +1e-8避免除零

    # 核心修改3：强制裁剪/填充到固定时间维度216（匹配模型输入）
    if mfcc.shape[1] > 216:
        mfcc = mfcc[:, :216]  # 裁剪到216
    elif mfcc.shape[1] < 216:
        pad_width = 216 - mfcc.shape[1]
        mfcc = np.pad(mfcc, ((0, 0), (0, pad_width)), mode='constant')

    mfcc_tensor = torch.tensor(mfcc, dtype=torch.float32).unsqueeze(0).to(DEVICE)
    return mfcc_tensor


def librosa_mel_spectrogram(signal, sr=SAMPLE_RATE):
    """Extract a normalized mel spectrogram."""
    signal_np = signal.squeeze(0).cpu().numpy()

    mel = librosa.feature.melspectrogram(
        y=signal_np,
        sr=sr,
        n_fft=1024,
        hop_length=2048,  # 同步调整hop_length
        n_mels=64,
        fmin=0.0,
        fmax=sr / 2
    )
    mel_db = librosa.amplitude_to_db(mel)
    mel_db = (mel_db - np.mean(mel_db)) / (np.std(mel_db) + 1e-8)

    # 强制匹配时间维度
    if mel_db.shape[1] > 216:
        mel_db = mel_db[:, :216]
    elif mel_db.shape[1] < 216:
        pad_width = 216 - mel_db.shape[1]
        mel_db = np.pad(mel_db, ((0, 0), (0, pad_width)), mode='constant')

    mel_tensor = torch.tensor(mel_db, dtype=torch.float32).unsqueeze(0).to(DEVICE)
    return mel_tensor


mfcc = librosa_mfcc
mel_spectrogram = librosa_mel_spectrogram


def track_info(index, position):
    label, path = available_tracks()[index]
    return {
        'name': class_mapping[label],
        'artist': os.path.basename(path),
        'mp3Url': path,
        'id': position,
        'style': label,
        'picUrl': '/static/user/logo.svg',
    }


def get_music():
    index = random.choice(list(available_tracks()))
    label, path = available_tracks()[index]
    return class_mapping[label], path, label


def get_music_list(initial):
    return [
        track_info(index, position)
        for position, index in enumerate(initial)
        if index in available_tracks()
    ]


def net_music_list():
    indices = list(available_tracks())
    return get_music_list(random.sample(indices, min(5, len(indices))))


def net_recommend_genre(genre_index=None, limit=5):
    if genre_index is None:
        genre_index = random.randrange(len(class_mapping))
    return recommend_similar_by_style(genre_index, limit)


def rank_tracks(genre_index, sample_count):
    if not isinstance(genre_index, int) or not 0 <= genre_index < len(class_mapping):
        raise ValueError('风格索引超出范围')
    indices = list(available_tracks())
    if not indices:
        return []
    sample = random.sample(indices, min(sample_count, len(indices)))
    dataset = get_dataset()
    model = get_model()
    results = []
    with torch.inference_mode():
        for position, index in enumerate(sample):
            feature, _, _ = dataset[index]
            score = model(feature.unsqueeze(0))[0][genre_index].item()
            results.append({**track_info(index, position), 'value': score})
    return sorted(results, key=lambda track: track['value'], reverse=True)


def net_predict_music(music_index):
    return rank_tracks(music_index, 20)[:5]


def get_predict_music(music_init_index):
    track = rank_tracks(music_init_index, 15)[0]
    return track['mp3Url'], class_mapping[music_init_index], track['name']


def preprocess_uploaded_audio(audio_file_path, target_sample_rate=SAMPLE_RATE, num_samples=NUM_SAMPLES):
    """Decode a bounded excerpt and prepare one model input."""
    waveform, _ = librosa.load(
        audio_file_path, sr=target_sample_rate, mono=True, duration=30,
    )
    if not waveform.size or not np.isfinite(waveform).all():
        raise ValueError('Audio contains no usable samples')
    if len(waveform) > num_samples:
        offset = (len(waveform) - num_samples) // 2
        waveform = waveform[offset:offset + num_samples]
    peak = float(np.max(np.abs(waveform)))
    if peak < 1e-4:
        raise ValueError('Audio excerpt is silent')
    waveform = waveform / peak
    if len(waveform) < num_samples:
        waveform = np.pad(waveform, (0, num_samples - len(waveform)))
    return mfcc(torch.from_numpy(waveform).unsqueeze(0), sr=target_sample_rate).unsqueeze(0)


def predict_uploaded_audio_style(audio_feature, filename=""):
    """Return the top label and unmodified softmax scores."""
    with torch.inference_mode():
        logits = get_model()(audio_feature)
        if logits.shape != (1, len(class_mapping)):
            raise RuntimeError('Unexpected genre model output shape')
        scores = F.softmax(logits, dim=1).squeeze(0).cpu().tolist()
    if not np.isfinite(scores).all():
        raise RuntimeError('Model returned invalid genre scores')
    style_index = int(np.argmax(scores))
    return class_mapping[style_index], style_index, dict(zip(class_mapping, scores))


def recommend_similar_by_style(style_index, limit=5):
    indices = [index for index, (label, _) in available_tracks().items() if label == style_index]
    return get_music_list(random.sample(indices, min(limit, len(indices))))
