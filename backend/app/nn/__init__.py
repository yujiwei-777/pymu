"""Paths and labels shared by training and inference."""
import os
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_WEIGHT_PATH = Path(os.getenv('MUSIC_MODEL_PATH', CURRENT_DIR / 'best_model_cuda.pth'))
ANNOTATIONS_FILE = Path(os.getenv('MUSIC_ANNOTATIONS', CURRENT_DIR / 'features_30_sec_final.csv'))
DEFAULT_AUDIO_DIR = CURRENT_DIR / 'GTZAN' / 'genres_original'
LEGACY_AUDIO_DIR = CURRENT_DIR.parent / 'mn' / 'GTZAN' / 'genres_original'
AUDIO_DIR = Path(os.getenv('MUSIC_AUDIO_DIR', DEFAULT_AUDIO_DIR if DEFAULT_AUDIO_DIR.is_dir() or not LEGACY_AUDIO_DIR.is_dir() else LEGACY_AUDIO_DIR))
SAMPLE_RATE = 22050
NUM_SAMPLES = SAMPLE_RATE * 20
CLASS_MAPPING = [
    'blues', 'classical', 'country', 'disco', 'hiphop',
    'jazz', 'metal', 'pop', 'reggae', 'rock',
]
class_mapping = CLASS_MAPPING

_PREDICTION_EXPORTS = {
    'get_music', 'get_music_list', 'get_predict_music', 'net_music_list',
    'net_predict_music', 'net_recommend_genre',
}


def __getattr__(name):
    if name in _PREDICTION_EXPORTS:
        from . import prediction
        return getattr(prediction, name)
    if name == 'GTZANDataset':
        from .GTZANDataset import GTZANDataset
        return GTZANDataset
    if name == 'AlexNet':
        from .net import AlexNet
        return AlexNet
    raise AttributeError(name)
