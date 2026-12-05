"""Generate small original samples so a clean install has playable tracks."""
import wave
from pathlib import Path

import numpy as np

from app import db
from app.models import Category, Item

TRACKS = (
    ('pymu-demo-night', '夜航', '流行', (60, 64, 67, 71, 67, 64, 62, 67), 0.40, '#0f766e'),
    ('pymu-demo-street', '街角回声', '爵士', (57, 60, 64, 67, 69, 67, 64, 60), 0.34, '#85572b'),
    ('pymu-demo-sunrise', '日出之前', '古典', (55, 62, 67, 71, 74, 71, 67, 62), 0.48, '#4b5563'),
)


def write_clip(path, notes, beat):
    rate = 16000
    t = np.arange(round(beat * rate)) / rate
    envelope = np.minimum(t / 0.025, 1) * np.maximum(1 - t / beat, 0)
    samples = []
    for note in notes * 2:
        frequency = 440 * 2 ** ((note - 69) / 12)
        signal = np.sin(2 * np.pi * frequency * t) + 0.24 * np.sin(4 * np.pi * frequency * t)
        samples.append(signal * envelope)
    with wave.open(str(path), 'wb') as audio:
        audio.setparams((1, 2, rate, 0, 'NONE', ''))
        audio.writeframes((np.concatenate(samples) * 10000).astype('<i2').tobytes())


def seed_demo_tracks(upload_folder):
    folder = Path(upload_folder)
    for key, name, genre, notes, beat, color in TRACKS:
        category = Category.query.filter_by(name=genre).first()
        if category is None:
            category = Category(name=genre)
            db.session.add(category)
        clip = folder / f'{key}.wav'
        cover = folder / f'{key}.svg'
        if not clip.exists():
            write_clip(clip, notes, beat)
        if not cover.exists():
            cover.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                f'<rect width="200" height="200" fill="{color}"/>'
                '<circle cx="100" cy="100" r="69" fill="#111827"/>'
                '<circle cx="100" cy="100" r="39" fill="none" stroke="#ffffff" opacity=".25"/>'
                '<circle cx="100" cy="100" r="15" fill="#e4e4e7"/></svg>',
                encoding='utf-8',
            )
        audio_path = f'/static/uploads/{clip.name}'
        if Item.query.filter_by(file_path=audio_path).first() is None:
            db.session.add(Item(
                category=category, name=name, summary='本地合成的演示曲目',
                detail='音频由项目脚本生成，用于试听及波形、频谱分析演示。',
                file_path=audio_path, cover_image=f'/static/uploads/{cover.name}',
            ))
    db.session.commit()
