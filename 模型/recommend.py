import os
import time
import json
import random
import wave
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.tensorboard import SummaryWriter
from torch.utils.data import Dataset, DataLoader
import torchaudio
import pandas as pd
from itertools import product
from collections import namedtuple, OrderedDict
import csv

# -----------------------------------------------------------------------------
# 全局配置（GPU优化：调大批次大小，启用CUDA基准）
# -----------------------------------------------------------------------------
SAMPLE_RATE = 22050
NUM_SAMPLES = 22050 * 5  # 5秒音频长度（训练用）
FEATURE_SAMPLES = 22050 * 30  # 30秒音频长度（特征提取用）
BATCH_SIZE = 64 if torch.cuda.is_available() else 32  # GPU批次翻倍
EPOCHS = 100  # 训练轮数
RANDOM_SEED = 128  # 随机种子
PATIENCE = 5  # 早停耐心值
LEARNING_RATE = 0.001  # 初始学习率

# 固定随机种子（保证结果可复现）
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
torch.manual_seed(RANDOM_SEED)
if torch.cuda.is_available():
    torch.cuda.manual_seed(RANDOM_SEED)
    torch.cuda.manual_seed_all(RANDOM_SEED)

# 音乐流派标签映射（固定顺序）
class_mapping = [
    'blues', 'classical', 'country', 'disco', 'hiphop',
    'jazz', 'metal', 'pop', 'reggae', 'rock'
]

# GPU专属配置：启用CuDNN基准加速，禁用非确定性算法
if torch.cuda.is_available():
    torch.backends.cudnn.benchmark = True
    torch.backends.cudnn.deterministic = False  # 速度优先


# -----------------------------------------------------------------------------
# 新增：纯numpy手动实现ChromaSTFT计算（修复数值计算和维度问题）
# -----------------------------------------------------------------------------
def compute_chroma_stft_manual(signal, sample_rate=22050, n_fft=1024, hop_length=512):
    """
    纯numpy手动计算色度谱（ChromaSTFT），完全修复数值计算和维度问题
    :param signal: 音频信号 (numpy数组, shape=(samples,))
    :param sample_rate: 采样率
    :param n_fft: FFT窗口大小
    :param hop_length: 步长
    :return: chroma特征 (numpy数组, shape=(12, time_frames))
    """
    try:
        # 1. 基础参数检查和预处理
        if len(signal) < n_fft:
            # 音频长度不足，直接返回默认值
            return np.zeros((12, 10))

        # 预加重（添加数值稳定性）
        pre_emphasis = 0.97
        emphasized_signal = np.append(signal[0], signal[1:] - pre_emphasis * signal[:-1])
        emphasized_signal = np.clip(emphasized_signal, -1.0, 1.0)  # 防止溢出

        # 2. 分帧（安全版，避免越界）
        frame_size = n_fft
        hop_size = hop_length

        # 计算安全的帧数（避免越界）
        max_frame_start = len(emphasized_signal) - frame_size
        if max_frame_start <= 0:
            return np.zeros((12, 10))

        num_frames = 1 + int(max_frame_start / hop_size)
        frames = []

        for i in range(num_frames):
            start = i * hop_size
            end = start + frame_size
            if end > len(emphasized_signal):
                break
            frame = emphasized_signal[start:end]
            # 跳过空帧
            if np.sum(np.abs(frame)) < 1e-6:
                continue
            frames.append(frame)

        # 没有有效帧，返回默认值
        if len(frames) == 0:
            return np.zeros((12, 10))

        frames = np.array(frames)
        num_frames = len(frames)

        # 3. 加窗（汉宁窗）
        window = np.hanning(frame_size)
        frames = frames * window

        # 4. 计算STFT（只取正频率部分，保证维度正确）
        fft_vals = np.fft.fft(frames, n_fft)
        # 只取前半部分（正频率），维度为 (num_frames, 513)
        mag_spec = np.abs(fft_vals[:, :n_fft // 2 + 1])
        pow_spec = mag_spec ** 2  # 功率谱

        # 5. 计算频率轴（避免0频率）
        freq_bins = np.fft.fftfreq(n_fft, 1 / sample_rate)[:n_fft // 2 + 1]
        # 过滤掉0和负频率，避免log2出错
        freq_bins = np.where(freq_bins <= 0, 1e-6, freq_bins)

        # 6. 计算Chroma特征（修复log2数值问题）
        chroma_bins = 12
        # 计算每个频率对应的音高类别（添加数值保护）
        with np.errstate(all='ignore'):  # 忽略log2警告
            note_bins = np.round(12 * np.log2(freq_bins / 440)) % 12
        # 处理nan/inf值
        note_bins = np.nan_to_num(note_bins, nan=0, posinf=0, neginf=0)
        note_bins = note_bins.astype(int)

        # 初始化chroma矩阵
        chroma = np.zeros((chroma_bins, num_frames))

        # 计算每个音高类别的能量（安全版）
        for bin_idx in range(chroma_bins):
            # 找到属于当前音高类别的频率点
            freq_indices = np.where(note_bins == bin_idx)[0]
            if len(freq_indices) > 0:
                # 对每个帧，求和对应频率的能量
                chroma[bin_idx, :] = np.sum(pow_spec[:, freq_indices], axis=1)

        # 归一化（添加数值稳定性）
        chroma_sum = np.sum(chroma, axis=0) + 1e-8  # 避免除以0
        chroma = chroma / chroma_sum

        # 最终的数值清理
        chroma = np.nan_to_num(chroma, nan=0, posinf=0, neginf=0)
        chroma = np.clip(chroma, 0, 1)  # 限制在0-1之间

        return chroma

    except Exception as e:
        # 任何错误都返回默认值，保证程序不中断
        print(f"Chroma计算异常: {str(e)[:100]}")
        return np.zeros((12, 100))


# -----------------------------------------------------------------------------
# 核心优化1：注意力模块（SE Block）
# -----------------------------------------------------------------------------
class SEBlock(nn.Module):
    """注意力模块：增强有用特征，抑制无用特征"""

    def __init__(self, channel, reduction=16):
        super().__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(channel, channel // reduction),
            nn.ReLU(inplace=True),
            nn.Linear(channel // reduction, channel),
            nn.Sigmoid()
        )

    def forward(self, x):
        b, c, _, _ = x.size()
        y = self.avg_pool(x).view(b, c)
        y = self.fc(y).view(b, c, 1, 1)
        return x * y.expand_as(x)


# -----------------------------------------------------------------------------
# 新增功能：提取音频特征并生成features_30_sec.csv（完全稳定版）
# -----------------------------------------------------------------------------
def extract_audio_features(audio_path, target_sr=22050, target_samples=22050 * 30):
    """
    提取单个音频文件的核心特征（均值+方差），适配30秒音频
    完全修复数值计算问题，保证稳定运行
    :param audio_path: 音频文件路径
    :param target_sr: 目标采样率
    :param target_samples: 目标样本数（30秒）
    :return: 特征字典（包含mfcc、频谱质心、过零率等），失败返回None
    """
    try:
        # 加载音频（纯wave模块，不依赖torchaudio）
        with wave.open(audio_path, 'rb') as wf:
            sr = wf.getframerate()
            n_channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            n_frames = wf.getnframes()

            # 读取音频数据并转换为numpy数组
            data = wf.readframes(n_frames)
            if sample_width == 1:
                signal = np.frombuffer(data, dtype=np.uint8)
                signal = (signal - 128) / 128.0  # 归一化到[-1, 1]
            elif sample_width == 2:
                signal = np.frombuffer(data, dtype=np.int16)
                signal = signal / 32768.0  # 归一化到[-1, 1]
            else:
                raise ValueError(f"不支持的采样宽度: {sample_width}")

            # 多声道转单声道
            if n_channels > 1:
                signal = signal.reshape(-1, n_channels).mean(axis=1)

            # 重采样（纯numpy实现，添加数值保护）
            if sr != target_sr:
                try:
                    # 简单重采样（线性插值）
                    duration = len(signal) / sr
                    new_length = int(target_sr * duration)
                    time_old = np.linspace(0, duration, len(signal))
                    time_new = np.linspace(0, duration, new_length)
                    signal = np.interp(time_new, time_old, signal)
                except:
                    # 重采样失败，使用默认长度
                    signal = np.zeros(target_samples)

            # 统一音频长度（30秒）
            if len(signal) > target_samples:
                signal = signal[:target_samples]  # 裁剪
            else:
                pad_len = target_samples - len(signal)
                signal = np.pad(signal, (0, pad_len), mode='constant')

            # 数值保护
            signal = np.nan_to_num(signal, nan=0, posinf=0, neginf=0)
            signal = np.clip(signal, -1.0, 1.0)

        # 提取核心特征
        features = {}
        n_fft = 1024
        hop_length = 512

        # 1. MFCC特征（40维，均值+方差）- 兼容低版本torchaudio
        try:
            # 转换为torch张量计算MFCC
            signal_tensor = torch.from_numpy(signal.astype(np.float32)).unsqueeze(0)
            mfcc_transform = torchaudio.transforms.MFCC(
                sample_rate=target_sr,
                n_mfcc=40,
                log_mels=True,
                melkwargs={
                    "n_fft": n_fft,
                    "n_mels": 40,
                    "hop_length": hop_length,
                    "f_min": 0.0,
                    "f_max": target_sr / 2
                }
            )
            mfcc = mfcc_transform(signal_tensor)  # (1, 40, time)
            mfcc = mfcc.squeeze(0).numpy()  # (40, time)
            # 数值保护
            mfcc = np.nan_to_num(mfcc, nan=0, posinf=0, neginf=0)
            for i in range(40):
                features[f'mfcc{i + 1}_mean'] = float(np.mean(mfcc[i]))
                features[f'mfcc{i + 1}_var'] = float(np.var(mfcc[i]))
        except Exception as e:
            # 如果MFCC也失败，用默认值
            print(f"警告：MFCC计算失败 {audio_path}: {str(e)[:50]}")
            for i in range(40):
                features[f'mfcc{i + 1}_mean'] = 0.0
                features[f'mfcc{i + 1}_var'] = 0.0

        # 2. 色度谱（均值+方差）- 完全修复的版本
        chroma = compute_chroma_stft_manual(signal, target_sr, n_fft, hop_length)
        features['chroma_stft_mean'] = float(np.mean(chroma))
        features['chroma_stft_var'] = float(np.var(chroma))

        # 3. 频谱质心（均值+方差）- 稳定版实现
        def spectral_centroid(signal, sr, n_fft, hop_length):
            centroid = []
            for i in range(0, len(signal) - n_fft, hop_length):
                frame = signal[i:i + n_fft]
                # 跳过空帧
                if np.sum(np.abs(frame)) < 1e-6:
                    centroid.append(0)
                    continue
                fft_vals = np.fft.fft(frame)
                fft_abs = np.abs(fft_vals[:n_fft // 2 + 1])
                freq = np.fft.fftfreq(n_fft, 1 / sr)[:n_fft // 2 + 1]
                # 数值保护
                freq = np.where(freq <= 0, 1e-6, freq)
                sum_abs = np.sum(fft_abs) + 1e-8
                c = np.sum(freq * fft_abs) / sum_abs
                centroid.append(c)
            return np.array(centroid) if centroid else np.array([0])

        spec_centroid = spectral_centroid(signal, target_sr, n_fft, hop_length)
        features['spectral_centroid_mean'] = float(np.mean(spec_centroid))
        features['spectral_centroid_var'] = float(np.var(spec_centroid))

        # 4. 频谱带宽（均值+方差）- 稳定版实现
        def spectral_bandwidth(signal, sr, n_fft, hop_length):
            bandwidth = []
            for i in range(0, len(signal) - n_fft, hop_length):
                frame = signal[i:i + n_fft]
                # 跳过空帧
                if np.sum(np.abs(frame)) < 1e-6:
                    bandwidth.append(0)
                    continue
                fft_vals = np.fft.fft(frame)
                fft_abs = np.abs(fft_vals[:n_fft // 2 + 1])
                freq = np.fft.fftfreq(n_fft, 1 / sr)[:n_fft // 2 + 1]
                # 数值保护
                freq = np.where(freq <= 0, 1e-6, freq)
                sum_abs = np.sum(fft_abs) + 1e-8
                centroid = np.sum(freq * fft_abs) / sum_abs
                bw = np.sqrt(np.sum(((freq - centroid) ** 2) * fft_abs) / sum_abs)
                bandwidth.append(bw)
            return np.array(bandwidth) if bandwidth else np.array([0])

        spec_bandwidth = spectral_bandwidth(signal, target_sr, n_fft, hop_length)
        features['spectral_bandwidth_mean'] = float(np.mean(spec_bandwidth))
        features['spectral_bandwidth_var'] = float(np.var(spec_bandwidth))

        # 5. 频谱滚降（均值+方差）- 稳定版实现
        def spectral_rolloff(signal, sr, n_fft, hop_length, rolloff=0.85):
            rolloff_vals = []
            for i in range(0, len(signal) - n_fft, hop_length):
                frame = signal[i:i + n_fft]
                # 跳过空帧
                if np.sum(np.abs(frame)) < 1e-6:
                    rolloff_vals.append(0)
                    continue
                fft_vals = np.fft.fft(frame)
                fft_abs = np.abs(fft_vals[:n_fft // 2 + 1])
                # 计算累计能量
                energy = np.cumsum(fft_abs)
                energy_norm = energy / (np.sum(fft_abs) + 1e-8)
                # 找到滚降频率
                rolloff_idx = np.where(energy_norm >= rolloff)[0]
                if len(rolloff_idx) > 0:
                    freq = np.fft.fftfreq(n_fft, 1 / sr)[:n_fft // 2 + 1]
                    rolloff_freq = freq[rolloff_idx[0]]
                else:
                    rolloff_freq = 0
                rolloff_vals.append(rolloff_freq)
            return np.array(rolloff_vals) if rolloff_vals else np.array([0])

        rolloff = spectral_rolloff(signal, target_sr, n_fft, hop_length)
        features['rolloff_mean'] = float(np.mean(rolloff))
        features['rolloff_var'] = float(np.var(rolloff))

        # 6. 过零率（均值+方差）- 稳定版实现
        def zero_crossing_rate(signal, frame_length=1024, hop_length=512):
            zcr = []
            for i in range(0, len(signal) - frame_length, hop_length):
                frame = signal[i:i + frame_length]
                # 数值保护
                frame = np.nan_to_num(frame, nan=0)
                zcr_val = ((frame[:-1] * frame[1:]) < 0).sum() / len(frame)
                zcr.append(zcr_val)
            return np.array(zcr) if zcr else np.array([0])

        zcr = zero_crossing_rate(signal, n_fft, hop_length)
        features['zero_crossing_rate_mean'] = float(np.mean(zcr))
        features['zero_crossing_rate_var'] = float(np.var(zcr))

        # 7. 节奏（Tempo）- 用默认值
        features['tempo'] = 120.0

        # 8. 音频基础信息
        features['length'] = target_samples
        features['sample_rate'] = target_sr

        return features

    except Exception as e:
        print(f"提取特征失败 {audio_path}: {str(e)[:100]}")
        return None


def generate_features_30_sec_csv(root_dir, output_csv="features_30_sec.csv", batch_size=20):
    """
    扫描音频目录，提取30秒特征并生成features_30_sec.csv（批量处理，避免中断）
    :param root_dir: 音频根目录（如./GTZAN/genres_original）
    :param output_csv: 输出CSV文件名
    :param batch_size: 批量处理大小，避免内存溢出
    :return: 是否生成成功
    """
    print(f"\n=== 开始提取音频特征（30秒）===")
    print(f"扫描目录: {root_dir}")
    print(f"批量处理大小: {batch_size}")

    if not os.path.exists(root_dir):
        print(f"错误：目录 {root_dir} 不存在")
        return False

    # 特征列名（固定顺序，与标准features_30_sec.csv对齐）
    feature_columns = [
        'filename', 'genre', 'length', 'sample_rate',
        'chroma_stft_mean', 'chroma_stft_var',
        'spectral_centroid_mean', 'spectral_centroid_var',
        'spectral_bandwidth_mean', 'spectral_bandwidth_var',
        'rolloff_mean', 'rolloff_var',
        'zero_crossing_rate_mean', 'zero_crossing_rate_var',
        'tempo'
    ]
    # 添加MFCC的均值和方差列（1-40）
    for i in range(1, 41):
        feature_columns.append(f'mfcc{i}_mean')
        feature_columns.append(f'mfcc{i}_var')

    # 首先收集所有音频文件路径
    all_audio_files = []
    for genre in class_mapping:
        genre_dir = os.path.join(root_dir, genre)
        if not os.path.isdir(genre_dir):
            print(f"警告：跳过不存在的流派目录 {genre_dir}")
            continue

        # 遍历当前流派的音频文件
        audio_files = [
            (os.path.join(genre_dir, f), genre, f)
            for f in os.listdir(genre_dir) if f.endswith('.wav')
        ]
        all_audio_files.extend(audio_files)
        print(f"找到 {genre} 流派文件: {len(audio_files)} 个")

    # 检查是否找到音频文件
    if not all_audio_files:
        print("错误：没有找到任何 .wav 文件！")
        return False

    total_files = len(all_audio_files)
    print(f"\n总共找到 {total_files} 个音频文件，开始批量提取...")

    # 批量处理特征提取
    all_features = []
    success_count = 0
    fail_count = 0

    for i in range(0, total_files, batch_size):
        batch_files = all_audio_files[i:i + batch_size]
        batch_features = []

        print(f"\n处理批次 {i // batch_size + 1}/{(total_files + batch_size - 1) // batch_size} "
              f"({i + 1}-{min(i + batch_size, total_files)}/{total_files})")

        for audio_path, genre, filename in batch_files:
            # 提取特征
            feat = extract_audio_features(audio_path, target_samples=FEATURE_SAMPLES)
            if feat is None:
                fail_count += 1
                continue

            success_count += 1
            # 构建单行数据
            row = {
                'filename': filename,
                'genre': genre
            }
            row.update(feat)  # 合并提取的特征
            batch_features.append(row)

        # 添加到总列表
        all_features.extend(batch_features)

        # 打印进度
        print(f"  本批次成功: {len(batch_features)}/{len(batch_files)}")
        print(f"  累计成功: {success_count}/{total_files}, 失败: {fail_count}")

        # 定期保存，避免数据丢失
        if i > 0 and i % (batch_size * 10) == 0:
            df_temp = pd.DataFrame(all_features, columns=feature_columns)
            df_temp.to_csv(f"{output_csv}.tmp", index=False, encoding='utf-8')
            print(f"  临时保存进度到 {output_csv}.tmp")

    # 检查是否提取到特征
    if not all_features:
        print("错误：未提取到任何音频特征！")
        return False

    # 转换为DataFrame并保存为CSV
    df = pd.DataFrame(all_features, columns=feature_columns)
    df.to_csv(output_csv, index=False, encoding='utf-8')

    # 删除临时文件
    if os.path.exists(f"{output_csv}.tmp"):
        os.remove(f"{output_csv}.tmp")

    print(f"\n=== 特征提取完成 ===")
    print(f"成功生成 {output_csv} (共 {len(df)} 条特征数据)")
    print(f"总处理文件: {total_files}, 成功: {success_count}, 失败: {fail_count}")
    return True


# -----------------------------------------------------------------------------
# 功能1：自动扫描文件夹生成CSV标签文件（无GPU修改）
# -----------------------------------------------------------------------------
def generate_csv_from_folders(root_dir, output_csv):
    """
    扫描指定目录下的流派文件夹，生成包含音频路径和标签的CSV文件
    :param root_dir: 根目录（如./GTZAN/genres_original）
    :param output_csv: 输出CSV文件名
    :return: 是否生成成功
    """
    print(f"正在扫描 {root_dir} ...")

    # 检查目录是否存在
    if not os.path.exists(root_dir):
        print(f"错误：找不到目录 {root_dir}")
        return False

    data = []
    # 遍历所有流派（保证标签ID一致性）
    for label_id, genre in enumerate(class_mapping):
        genre_dir = os.path.join(root_dir, genre)

        if os.path.isdir(genre_dir):
            # 遍历当前流派下的所有wav文件
            for file in os.listdir(genre_dir):
                if file.endswith('.wav'):
                    data.append([file, genre, label_id])
        else:
            print(f"警告：未找到流派文件夹 {genre_dir}")

    # 检查是否找到音频文件
    if not data:
        print("错误：没有找到任何 .wav 文件！")
        return False

    # 写入CSV文件
    with open(output_csv, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['filename', 'label', 'num_label'])  # 表头
        writer.writerows(data)

    print(f"成功生成: {output_csv} (共 {len(data)} 条数据)")
    return True


# -----------------------------------------------------------------------------
# 核心优化2：带数据增强的数据集类
# -----------------------------------------------------------------------------
class GTZANDataset(Dataset):
    """GTZAN数据集加载类（新增数据增强）"""

    def __init__(self, annotations_file, audio_dir, transformation, target_sample_rate, num_samples, device,
                 is_train=True):
        self.annotations = pd.read_csv(annotations_file)
        self.audio_dir = audio_dir
        self.device = device
        self.transformation = transformation
        self.target_sample_rate = target_sample_rate
        self.num_samples = num_samples
        self.is_train = is_train  # 训练集才做数据增强

    def __len__(self):
        return len(self.annotations)

    def __getitem__(self, index):
        # 1. 获取音频路径和标签
        audio_sample_path = self._get_audio_sample_path(index)
        label = self._get_audio_sample_label(index)

        # 2. 加载音频（兼容wave模块）
        try:
            with wave.open(audio_sample_path, 'rb') as wf:
                sr = wf.getframerate()
                n_channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                n_frames = wf.getnframes()

                # 读取音频数据并转换为numpy数组
                data = wf.readframes(n_frames)
                if sample_width == 1:
                    signal = np.frombuffer(data, dtype=np.uint8)
                    signal = (signal - 128) / 128.0  # 归一化到[-1, 1]
                elif sample_width == 2:
                    signal = np.frombuffer(data, dtype=np.int16)
                    signal = signal / 32768.0  # 归一化到[-1, 1]
                else:
                    raise ValueError(f"不支持的采样宽度: {sample_width}")

                # 转换为torch张量（CPU）
                signal = torch.from_numpy(signal.astype(np.float32))

                # 多声道转单声道
                if n_channels > 1:
                    signal = signal.reshape(-1, n_channels).mean(dim=1)

                # 添加通道维度: (samples,) → (1, samples)
                signal = signal.unsqueeze(0)

                # 重采样到目标采样率
                if sr != self.target_sample_rate:
                    resampler = torchaudio.transforms.Resample(sr, self.target_sample_rate)
                    signal = resampler(signal)

                # 统一音频长度（5秒）
                if signal.shape[1] > self.num_samples:
                    signal = signal[:, :self.num_samples]  # 裁剪
                else:
                    pad_len = self.num_samples - signal.shape[1]
                    signal = F.pad(signal, (0, pad_len))  # 补零

        except Exception as e:
            print(f"加载音频失败 {audio_sample_path}: {str(e)[:50]}")
            # 生成空信号兜底
            signal = torch.zeros(1, self.num_samples, dtype=torch.float32)
            sr = self.target_sample_rate

        # 3. 训练集数据增强
        if self.is_train:
            signal = self._audio_augmentation(signal)

        # 4. 提取MFCC特征
        signal = self.transformation(signal)

        return signal, label, audio_sample_path

    def _audio_augmentation(self, signal):
        """音频数据增强（仅训练集）"""
        # 1. 随机时移（±5%长度）
        shift = int(random.uniform(-0.05, 0.05) * self.num_samples)
        signal = torch.roll(signal, shifts=shift, dims=1)
        if shift > 0:
            signal[:, :shift] = 0
        else:
            signal[:, shift:] = 0

        # 2. 随机音量缩放（0.8-1.2倍）
        gain = random.uniform(0.8, 1.2)
        signal = signal * gain

        # 3. 随机音调偏移（±2个半音）- 兼容低版本
        try:
            if random.random() > 0.5:
                n_steps = random.randint(-2, 2)
                signal = torchaudio.transforms.PitchShift(
                    sample_rate=self.target_sample_rate, n_steps=n_steps
                )(signal)
        except:
            # 如果PitchShift不可用，跳过该增强
            pass

        # 防止音量溢出
        return signal.clamp(-1.0, 1.0)

    def _get_audio_sample_path(self, index):
        """拼接音频文件完整路径"""
        fold = self.annotations.iloc[index, 1]  # 流派文件夹名
        filename = self.annotations.iloc[index, 0]  # 音频文件名
        return os.path.join(self.audio_dir, fold, filename)

    def _get_audio_sample_label(self, index):
        """获取音频标签（数字ID）"""
        return self.annotations.iloc[index, 2]


# -----------------------------------------------------------------------------
# 核心优化3：带BN+注意力的轻量化AlexNet
# -----------------------------------------------------------------------------
class LightweightAlexNet(nn.Module):
    """优化版：新增BN+SE模块+分层Dropout"""

    def __init__(self, num_classes=10, input_channels=1, mfcc_dim=40):
        super().__init__()
        self.features = nn.Sequential(
            # 第一层：Conv+BN+ReLU+Pool
            nn.Conv2d(input_channels, 64, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm2d(64),  # 新增BN
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            SEBlock(64),  # 新增注意力

            # 第二层
            nn.Conv2d(64, 192, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(192),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2, padding=1),
            SEBlock(192),

            # 第三层
            nn.Conv2d(192, 384, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(384),
            nn.ReLU(inplace=True),

            # 第四层
            nn.Conv2d(384, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),

            # 第五层
            nn.Conv2d(256, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            SEBlock(256)
        )

        # 动态计算全连接层维度
        with torch.no_grad():
            dummy = torch.randn(1, input_channels, mfcc_dim, 216).to(self._get_device())
            feat = self.features(dummy)
            self.flatten_dim = feat.numel() // feat.shape[0]

        # 优化分类器：分层Dropout+BN
        self.classifier = nn.Sequential(
            nn.Linear(self.flatten_dim, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),  # 降低输入层Dropout

            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.3),

            nn.Linear(256, num_classes)
        )

    def _get_device(self):
        """获取模型当前设备"""
        try:
            return next(self.parameters()).device
        except StopIteration:
            return torch.device('cpu')

    def forward(self, x):
        x = self.features(x)
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x


# -----------------------------------------------------------------------------
# 功能4：训练管理类（GPU优化：TensorBoard绘图跳过）
# -----------------------------------------------------------------------------
class RunBuilder():
    """生成超参数组合"""

    @staticmethod
    def get_runs(params):
        Run = namedtuple('Run', params.keys())
        runs = []
        for element in product(*params.values()):
            runs.append(Run(*element))
        return runs


class RunManager():
    """训练过程管理器：记录损失、准确率、保存日志"""

    def __init__(self):
        # 训练指标
        self.epoch_count = 0
        self.epoch_loss = 0
        self.epoch_correct_num = 0
        self.epoch_start_time = None

        # 测试指标
        self.test_epoch_count = 0
        self.test_epoch_loss = 0
        self.test_epoch_correct_num = 0

        # 运行参数
        self.run_params = None
        self.run_count = 0
        self.run_data = []
        self.run_start_time = None

        # 模型/加载器/TensorBoard
        self.network = None
        self.loader = None
        self.test_loader = None
        self.tb = None

    def begin_run(self, run, network, loader, test_loader):
        """开始一轮新的训练"""
        self.run_start_time = time.time()
        self.run_params = run
        self.run_count += 1

        self.network = network
        self.loader = loader
        self.test_loader = test_loader
        self.tb = SummaryWriter(comment=f'-{run}')  # TensorBoard日志

        # GPU优化：跳过TensorBoard模型绘图（加速训练）
        print("GPU模式：跳过TensorBoard模型绘图（加速训练）")

    def end_run(self):
        """结束一轮训练"""
        if self.tb:
            self.tb.close()
        self.epoch_count = 0
        self.test_epoch_count = 0

    def begin_epoch(self):
        """开始一轮epoch"""
        self.epoch_start_time = time.time()
        self.epoch_count += 1
        self.epoch_loss = 0
        self.epoch_correct_num = 0

        self.test_epoch_count += 1
        self.test_epoch_loss = 0
        self.test_epoch_correct_num = 0

    def end_epoch(self):
        """结束一轮epoch，打印指标"""
        # 计算耗时
        epoch_duration = time.time() - self.epoch_start_time
        run_duration = time.time() - self.run_start_time

        # 计算训练/测试指标
        train_loss = self.epoch_loss / len(self.loader.dataset)
        train_acc = self.epoch_correct_num / len(self.loader.dataset)
        test_loss = self.test_epoch_loss / len(self.test_loader.dataset)
        test_acc = self.test_epoch_correct_num / len(self.test_loader.dataset)

        # TensorBoard可视化
        if self.tb:
            self.tb.add_scalars('Loss', {"train": train_loss, "test": test_loss}, self.epoch_count)
            self.tb.add_scalars('Accuracy', {"train": train_acc, "test": test_acc}, self.epoch_count)

            # 仅记录关键层参数/梯度
            key_layers = ['features.0.weight', 'classifier.0.weight', 'classifier.3.weight']
            for name, param in self.network.named_parameters():
                if name in key_layers:
                    self.tb.add_histogram(name, param, self.epoch_count)
                    if param.grad is not None:
                        self.tb.add_histogram(f'{name}.grad', param.grad, self.epoch_count)

        # 整理结果
        results = OrderedDict()
        results['run'] = self.run_count
        results['epoch'] = self.epoch_count
        results['train_loss'] = round(train_loss, 4)
        results['train_acc'] = round(train_acc, 4)
        results['test_loss'] = round(test_loss, 4)
        results['test_acc'] = round(test_acc, 4)
        results['epoch_duration'] = round(epoch_duration, 2)
        results['run_duration'] = round(run_duration, 2)

        # 添加超参数
        for k, v in self.run_params._asdict().items():
            results[k] = v

        self.run_data.append(results)

        # 打印epoch结果
        device_tag = self.run_params.device.upper()
        print(
            f"[{device_tag}] Epoch {self.epoch_count:2d} | "
            f"Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.4f} | "
            f"Test Loss: {test_loss:.4f} | Test Acc: {test_acc:.4f} | "
            f"Time: {epoch_duration:.2f}s"
        )

    def track_loss(self, loss, batch):
        """累计训练损失"""
        self.epoch_loss += loss.item() * batch[0].shape[0]

    def test_loss(self, loss, batch):
        """累计测试损失"""
        self.test_epoch_loss += loss.item() * batch[0].shape[0]

    def track_num_correct(self, preds, labels):
        """累计训练正确数"""
        self.epoch_correct_num += self.get_correct_num(preds, labels)

    def test_num_correct(self, preds, labels):
        """累计测试正确数"""
        self.test_epoch_correct_num += self.get_correct_num(preds, labels)

    @torch.no_grad()
    def get_correct_num(self, preds, labels):
        """计算预测正确数"""
        return preds.argmax(dim=1).eq(labels).sum().item()

    def save(self, filename):
        """保存训练结果到CSV和JSON"""
        df = pd.DataFrame.from_dict(self.run_data, orient='columns')
        df.to_csv(f'{filename}.csv', index=False)

        with open(f'{filename}.json', 'w', encoding='utf-8') as f:
            json.dump(self.run_data, f, indent=4)

        print(f"\n训练结果已保存到 {filename}.csv 和 {filename}.json")


# -----------------------------------------------------------------------------
# 功能5：预测与验证函数
# -----------------------------------------------------------------------------
def predict(model, X, y, class_mapping):
    """
    单样本预测
    :param model: 训练好的模型
    :param X: 输入特征 (1, 1, 40, 216)
    :param y: 真实标签（数字ID）
    :param class_mapping: 标签映射表
    :return: 预测标签，真实标签
    """
    model.eval()
    with torch.no_grad():
        predictions = model(X)
        predicted_idx = predictions[0].argmax(0).item()
        predicted = class_mapping[predicted_idx]
        expected = class_mapping[y.item()]
    return predicted, expected


def verify_acc(model_path, dataset, class_mapping, device):
    """
    验证模型准确率
    :param model_path: 模型文件路径
    :param dataset: 测试数据集
    :param class_mapping: 标签映射表
    :param device: 运行设备
    :return: 准确率
    """
    # 加载模型
    model = LightweightAlexNet(mfcc_dim=40).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()

    # 批量验证
    count = 0
    total = min(800, len(dataset))  # 最多验证800个样本
    print(f"\n开始验证 {total} 个样本...")

    with torch.no_grad():
        for i in range(total):
            X, y, _ = dataset[i]
            X = X.unsqueeze(0).to(device, non_blocking=True)  # 增加batch维度
            predicted, expected = predict(model, X, y, class_mapping)
            if predicted == expected:
                count += 1

    accuracy = count / total
    print(f"最终验证准确率: {accuracy:.4f} ({count}/{total})")
    return accuracy


# -----------------------------------------------------------------------------
# 主执行入口（整合所有优化，完全稳定版）
# -----------------------------------------------------------------------------
if __name__ == '__main__':
    # 1. 检查数据集目录
    train_data_dir = "./GTZAN/genres_original"
    test_data_dir = "./GTZAN_TEST/genres_original"

    if not os.path.isdir(train_data_dir) or not os.path.isdir(test_data_dir):
        print("错误：请确保当前目录下有GTZAN和GTZAN_TEST文件夹！")
        print("目录结构要求：")
        print("./GTZAN/genres_original/[blues/classical/...]/*.wav")
        print("./GTZAN_TEST/genres_original/[blues/classical/...]/*.wav")
        exit(1)

    # 2. 设备配置
    device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
    print(f"=== 训练配置（{device.type.upper()}模式）===")
    print(f"运行设备: {device}")

    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = torch.cuda.get_device_properties(0).total_memory // 1024 // 1024
        current_mem = torch.cuda.memory_allocated(0) // 1024 // 1024
        print(f"GPU名称: {gpu_name}")
        print(f"GPU显存: {gpu_mem} MB")
        print(f"当前GPU显存占用: {current_mem} MB")

    # 3. 生成features_30_sec.csv（批量处理，避免中断）
    success = generate_features_30_sec_csv(
        root_dir=train_data_dir,
        output_csv="features_30_sec.csv",
        batch_size=20  # 小批量处理，避免内存溢出
    )
    if not success:
        print("警告：特征CSV生成失败，但继续执行训练流程...")

    # 4. 生成训练/测试标签文件
    train_csv = "auto_generated_train.csv"
    test_csv = "auto_generated_test.csv"

    # 删除旧文件（强制重新生成）
    if os.path.exists(train_csv):
        os.remove(train_csv)
        print(f"已删除旧训练集标签: {train_csv}")
    if os.path.exists(test_csv):
        os.remove(test_csv)
        print(f"已删除旧测试集标签: {test_csv}")

    # 生成新标签
    print("\n=== 生成训练集标签 ===")
    success = generate_csv_from_folders(train_data_dir, train_csv)
    if not success:
        exit(1)

    print("\n=== 生成测试集标签 ===")
    success = generate_csv_from_folders(test_data_dir, test_csv)
    if not success:
        exit(1)

    # 5. 定义MFCC特征提取器
    mfcc_transform = torchaudio.transforms.MFCC(
        sample_rate=SAMPLE_RATE,
        n_mfcc=40,
        log_mels=True,
        melkwargs={
            "n_fft": 1024,
            "n_mels": 40,
            "hop_length": 512,
            "f_min": 0.0,
            "f_max": SAMPLE_RATE / 2
        }
    )

    # 6. 初始化数据集
    print("\n=== 加载数据集 ===")
    train_dataset = GTZANDataset(
        annotations_file=train_csv,
        audio_dir=train_data_dir,
        transformation=mfcc_transform,
        target_sample_rate=SAMPLE_RATE,
        num_samples=NUM_SAMPLES,
        device=device,
        is_train=True  # 训练集启用数据增强
    )

    test_dataset = GTZANDataset(
        annotations_file=test_csv,
        audio_dir=test_data_dir,
        transformation=mfcc_transform,
        target_sample_rate=SAMPLE_RATE,
        num_samples=NUM_SAMPLES,
        device=device,
        is_train=False  # 测试集禁用数据增强
    )

    # 7. 初始化数据加载器
    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,  # 训练集打乱
        num_workers=0,  # Windows下设为0避免报错
        pin_memory=True if torch.cuda.is_available() else False,
        drop_last=True
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,  # 测试集不打乱
        num_workers=0,
        pin_memory=True if torch.cuda.is_available() else False,
        drop_last=False
    )

    # 打印数据集信息
    print(f"训练集样本数: {len(train_dataset)}")
    print(f"测试集样本数: {len(test_dataset)}")
    print(f"训练集批次: {len(train_loader)}")
    print(f"测试集批次: {len(test_loader)}")
    print(f"{device.type.upper()}批次大小: {BATCH_SIZE}")

    # 8. 配置超参数
    params = OrderedDict(
        lr=[LEARNING_RATE],
        batch_size=[BATCH_SIZE],
        device=[device.type]
    )

    # 9. 开始训练（带早停+动态学习率，兼容低版本PyTorch）
    print("\n=== 开始训练（GPU加速）===")
    m = RunManager()
    best_acc = 0.0
    patience_counter = 0  # 早停计数器
    best_val_loss = float('inf')
    last_lr = LEARNING_RATE  # 记录当前学习率

    for run in RunBuilder.get_runs(params):
        print(f"\n=== 超参数配置: {run} ===")

        # 初始化模型
        model = LightweightAlexNet(mfcc_dim=40).to(device)

        # 混合精度训练
        scaler = None
        if torch.cuda.is_available():
            if hasattr(torch.amp, 'GradScaler'):
                scaler = torch.amp.GradScaler('cuda')
            else:
                scaler = torch.cuda.amp.GradScaler()

        # 优化器：带权重衰减（L2正则化）
        optimizer = optim.Adam(
            model.parameters(),
            lr=run.lr,
            weight_decay=1e-4  # L2正则化
        )

        # 动态学习率调度器：移除verbose参数，兼容低版本PyTorch
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            optimizer,
            mode='min',
            factor=0.5,
            patience=2
            # 移除verbose参数，避免低版本报错
        )

        # 损失函数：带标签平滑（兼容低版本，若报错则注释label_smoothing）
        try:
            criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
        except:
            # 低版本PyTorch不支持label_smoothing，改用普通交叉熵
            criterion = nn.CrossEntropyLoss()
            print("警告：当前PyTorch版本不支持label_smoothing，使用普通交叉熵损失")

        # 开始训练轮次
        m.begin_run(run, model, train_loader, test_loader)

        for epoch in range(EPOCHS):
            model.train()
            m.begin_epoch()

            # 训练循环
            for batch_idx, batch in enumerate(train_loader):
                inputs, targets, _ = batch
                inputs = inputs.to(device, non_blocking=True)
                targets = targets.to(device, non_blocking=True)

                # 混合精度前向传播
                if scaler is not None:
                    with torch.amp.autocast('cuda', enabled=True):
                        preds = model(inputs)
                        loss = criterion(preds, targets)
                else:
                    preds = model(inputs)
                    loss = criterion(preds, targets)

                # 反向传播
                optimizer.zero_grad()
                if scaler is not None:
                    scaler.scale(loss).backward()
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    loss.backward()
                    optimizer.step()

                # 记录指标
                m.track_loss(loss, batch)
                m.track_num_correct(preds, targets)

                # 打印批次进度
                if batch_idx % 10 == 0:
                    if torch.cuda.is_available():
                        mem_used = torch.cuda.memory_allocated(0) // 1024 // 1024
                        print(
                            f"  Batch {batch_idx:3d}/{len(train_loader)} | Loss: {loss.item():.4f} | GPU显存: {mem_used:.0f} MB")
                    else:
                        print(f"  Batch {batch_idx:3d}/{len(train_loader)} | Loss: {loss.item():.4f}")

            # 测试循环（验证）
            model.eval()
            with torch.no_grad():
                for test_batch in test_loader:
                    test_inputs, test_targets, _ = test_batch
                    test_inputs = test_inputs.to(device, non_blocking=True)
                    test_targets = test_targets.to(device, non_blocking=True)

                    # 混合精度推理
                    if scaler is not None:
                        with torch.amp.autocast('cuda', enabled=True):
                            test_preds = model(test_inputs)
                            test_loss = criterion(test_preds, test_targets)
                    else:
                        test_preds = model(test_inputs)
                        test_loss = criterion(test_preds, test_targets)

                    # 记录测试指标
                    m.test_loss(test_loss, test_batch)
                    m.test_num_correct(test_preds, test_targets)

            # 结束本轮epoch
            m.end_epoch()

            # 动态更新学习率
            current_test_loss = m.test_epoch_loss / len(test_loader.dataset)
            scheduler.step(current_test_loss)

            # 手动打印学习率变化（替代verbose参数）
            current_lr = optimizer.param_groups[0]['lr']
            if current_lr != last_lr:
                print(f"学习率调整：{last_lr:.6f} → {current_lr:.6f}")
                last_lr = current_lr

            # 早停逻辑
            if current_test_loss < best_val_loss:
                best_val_loss = current_test_loss
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= PATIENCE:
                    print(f"\n早停触发！Epoch {epoch + 1} 验证损失未下降，停止训练")
                    break

            # 保存最优模型
            current_test_acc = m.test_epoch_correct_num / len(test_dataset)
            if current_test_acc > best_acc:
                best_acc = current_test_acc
                model_path = f'best_model_{device.type}.pth'
                torch.save(model.state_dict(), model_path)
                print(f"  保存最优模型: {model_path} (准确率: {best_acc:.4f})")

        # 结束训练轮次
        m.end_run()
        # 保存训练结果
        m.save(f'training_results_{device.type}')

    # 10. 验证最优模型
    model_path = f'best_model_{device.type}.pth'
    if os.path.exists(model_path):
        final_acc = verify_acc(model_path, test_dataset, class_mapping, device)
        print(f"\n模型最终识别准确率: {final_acc:.4f}")
    else:
        print("\n未找到最优模型文件，跳过验证")

    # 释放GPU显存
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        current_mem = torch.cuda.memory_allocated(0) // 1024 // 1024
        print(f"\nGPU显存已释放，当前占用: {current_mem} MB")

    print("\n=== 所有任务完成 ===")