import csv
import os

import librosa
import torch
from torch.utils.data import Dataset


class GTZANDataset(Dataset):
    def __init__(self,
                 annotations_file,
                 audio_dir,
                 transformation,
                 target_sample_rate,
                 num_samples,
                 device):
        with open(annotations_file, encoding='utf-8-sig', newline='') as source:
            rows = csv.reader(source)
            next(rows, None)
            self.annotations = [(row[1], row[-2], int(row[-1])) for row in rows if row]
        self.audio_dir = audio_dir
        self.device = device
        self.transformation = transformation
        self.target_sample_rate = target_sample_rate
        self.num_samples = num_samples

    def __len__(self):
        return len(self.annotations)

    def metadata(self, index):
        filename, genre, label = self.annotations[index]
        return label, os.path.join(self.audio_dir, genre, filename)

    def __getitem__(self, index):
        label, path = self.metadata(index)
        signal, _ = librosa.load(
            path, sr=self.target_sample_rate, mono=True,
            duration=self.num_samples / self.target_sample_rate,
        )
        signal = torch.as_tensor(signal, dtype=torch.float32, device=self.device).unsqueeze(0)
        padding = self.num_samples - signal.shape[1]
        if padding > 0:
            signal = torch.nn.functional.pad(signal, (0, padding))
        return self.transformation(signal[:, :self.num_samples]), label, path
