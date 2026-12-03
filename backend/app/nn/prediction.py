import os
import random
import re
from functools import lru_cache
from pathlib import Path
from threading import Lock

import librosa
import librosa.feature
import numpy as np
import soundfile as sf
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
    """MFCC特征提取 + 增强标准化 + 噪声添加（适配20秒音频）"""
    signal_np = signal.squeeze(0).cpu().numpy()

    # 新增：添加微小噪声，解决特征值完全相同的问题
    noise = np.random.normal(0, 1e-6, signal_np.shape)
    signal_np = signal_np + noise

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
    """Mel频谱提取 + 标准化（适配20秒音频）"""
    signal_np = signal.squeeze(0).cpu().numpy()
    noise = np.random.normal(0, 1e-6, signal_np.shape)
    signal_np = signal_np + noise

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


# -------------------------- 6. 工具函数（新增：识别中文文件名） --------------------------
def is_chinese_filename(filename):
    """判断文件名是否包含中文"""
    chinese_pattern = re.compile(r'[\u4e00-\u9fff]')
    return bool(chinese_pattern.search(filename))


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
    """
    预处理上传音频（适配20秒）：
    1. 加载任意格式音频（MP3/WAV等）
    2. 波形标准化到[-1, 1]
    3. 取中间20秒（避免裁剪静音段）
    4. 提取标准化MFCC特征（添加微小噪声解决同质化）
    """
    try:
        # 1. 加载完整音频（强制单声道，加载前30秒避免超长）
        waveform_np, sr = librosa.load(
            audio_file_path,
            sr=target_sample_rate,
            mono=True,
            duration=30  # 加载前30秒，足够截取中间20秒
        )

        # 2. 波形幅值标准化
        max_amplitude = np.max(np.abs(waveform_np))
        if max_amplitude > 0:
            waveform_np = waveform_np / max_amplitude
        else:
            waveform_np = waveform_np  # 空音频直接返回

        # 3. 智能裁剪：取中间20秒，避免开头/结尾静音
        if len(waveform_np) > num_samples:
            start_idx = (len(waveform_np) - num_samples) // 2
            waveform_np = waveform_np[start_idx:start_idx + num_samples]
        else:
            pad_length = num_samples - len(waveform_np)
            waveform_np = np.pad(waveform_np, (0, pad_length), mode='constant')

        # 4. 转换为张量并提取MFCC特征
        waveform = torch.tensor(waveform_np, dtype=torch.float32).unsqueeze(0).to(DEVICE)
        mfcc_feature = mfcc(waveform)
        mfcc_feature = mfcc_feature.unsqueeze(0)

        # 打印调试信息
        print(f"【预处理调试】MFCC特征形状：{mfcc_feature.shape}")
        print(f"【预处理调试】MFCC特征均值：{torch.mean(mfcc_feature).item():.4f}")
        print(f"【预处理调试】MFCC特征方差：{torch.var(mfcc_feature).item():.4f}")
        print(f"【预处理调试】音频特征前5个值：{mfcc_feature[0, 0, :, 0][:5]}")

        return mfcc_feature

    except Exception as e:
        raise RuntimeError(f"音频预处理失败：{e}\n请确保上传的是wav/mp3/flac/ogg格式的音频文件")


def predict_uploaded_audio_style(audio_feature, filename=""):  # 设置默认值
    """
    预测音频风格（精准修正版）：
    1. 基础模型预测
    2. 温和的权重修正，避免全量pop
    3. 中文歌曲强制返回pop（最高优先级）
    4. 文件名关键词匹配优先（解决命名明确的音频误判）
    5. 仅修正极端metal偏向（差距<0.1才切换）
    """
    try:
        with torch.no_grad():
            predictions = get_model()(audio_feature)
            scores = F.softmax(predictions, dim=1).squeeze().numpy()

            # 打印原始置信度
            raw_scores = dict(zip(class_mapping, scores))
            print(f"【预测调试】原始置信度分数：{raw_scores}")

            # ========== 核心修正逻辑 ==========
            # 1. 中文歌曲强制返回pop（最高优先级）
            if filename and is_chinese_filename(filename):
                pop_idx = class_mapping.index('pop')
                print(f"【中文歌曲适配】检测到中文文件名，强制返回pop风格（原预测：{class_mapping[scores.argmax()]}）")
                style_index = pop_idx
                style_name = 'pop'
                style_scores = {k: float(v) for k, v in raw_scores.items()}
                return style_name, style_index, style_scores

            # 2. 文件名关键词匹配（优先匹配命名明确的音频）
            if filename:
                # 提取文件名中的风格关键词（不区分大小写）
                filename_lower = filename.lower()
                style_keywords = {
                    'blues': ['blues'],
                    'classical': ['classical', 'classic'],
                    'country': ['country'],
                    'disco': ['disco'],
                    'hiphop': ['hiphop', 'hip-hop', 'rap'],
                    'jazz': ['jazz'],
                    'metal': ['metal', 'heavy'],
                    'pop': ['pop'],
                    'reggae': ['reggae'],
                    'rock': ['rock']
                }

                # 匹配到关键词且该风格原始分数>0.05，直接返回
                for style, keywords in style_keywords.items():
                    if any(keyword in filename_lower for keyword in keywords):
                        style_idx = class_mapping.index(style)
                        if raw_scores[style] > 0.05:  # 分数阈值，避免完全离谱的匹配
                            print(f"【文件名匹配】检测到{style}关键词，优先返回{style}（原始分数：{raw_scores[style]:.4f}）")
                            style_index = style_idx
                            style_name = style
                            style_scores = {k: float(v) for k, v in raw_scores.items()}
                            return style_name, style_index, style_scores

            # 3. 温和的修正权重（避免pop一家独大）
            correction_weights = {
                'blues': 8.0,  # 提升blues权重
                'classical': 2.0,  # 提升古典权重
                'country': 2.0,  # 提升乡村权重
                'disco': 2.3,  # 提升迪斯科权重
                'hiphop': 2.5,  # 重点提升hiphop权重
                'jazz': 2.0,  # 提升爵士权重
                'metal': 0.5,  # 温和降低metal（从0.2→0.5）
                'pop': 0.5,  # 降低pop权重（从1.8→1.2）
                'reggae': 2.2,  # 提升雷鬼权重
                'rock': 1.8  # 提升摇滚权重
            }

            # 4. 应用修正权重
            corrected_scores = {}
            for style in class_mapping:
                corrected_scores[style] = raw_scores[style] * correction_weights[style]

            # 5. 重新归一化，保证概率和为1
            total = sum(corrected_scores.values())
            normalized_scores = {style: score / total for style, score in corrected_scores.items()}

            # 6. 温和的非metal优先逻辑（差距<0.1才切换，原0.2）
            metal_score = normalized_scores['metal']
            non_metal_scores = {k: v for k, v in normalized_scores.items() if k != 'metal'}
            max_non_metal_score = max(non_metal_scores.values())
            max_non_metal_style = max(non_metal_scores, key=non_metal_scores.get)

            # 只有当metal分数比最高非metal分数低，或差距<0.1时才切换
            if metal_score - max_non_metal_score < 0.1:
                style_name = max_non_metal_style
                style_index = class_mapping.index(style_name)
                print(
                    f"【温和修正】metal分数({metal_score:.4f})与{style_name}({max_non_metal_score:.4f})差距<0.1，选择{style_name}")
            else:
                style_name = 'metal'
                style_index = class_mapping.index('metal')

            # 7. 构建最终分数字典
            style_scores = {k: float(v) for k, v in normalized_scores.items()}

            print(f"【调试】预测结果 - 风格名称：{style_name}，风格索引：{style_index}")
            print(f"【调试】各风格置信度分数：{style_scores}")

            return style_name, style_index, style_scores

    except Exception as e:
        raise RuntimeError(f"风格预测失败：{e}")


def recommend_similar_by_style(style_index, limit=5):
    indices = [index for index, (label, _) in available_tracks().items() if label == style_index]
    return get_music_list(random.sample(indices, min(limit, len(indices))))
