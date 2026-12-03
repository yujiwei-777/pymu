"""Run MDX23 on the audio files in the input directory."""
import argparse
import subprocess
import sys
from pathlib import Path


def enabled(value):
    if value.lower() not in {'true', 'false'}:
        raise argparse.ArgumentTypeError('Use true or false')
    return value.lower() == 'true'


def main():
    parser = argparse.ArgumentParser()
    model_flags = ('use_InstVoc', 'use_Kim_MelRoformer', 'use_BSRoformer')
    for flag in model_flags:
        parser.add_argument(f'--{flag}', type=enabled, nargs='?', const=True, default=False)
    parser.add_argument('--cpu', action='store_true')
    options = parser.parse_args()

    root = Path(__file__).resolve().parent
    input_dir = root / 'input'
    input_dir.mkdir(exist_ok=True)
    flags = [f'--{name}' for name in (*model_flags, 'cpu') if getattr(options, name)]
    for track in sorted(input_dir.iterdir()):
        if track.is_file():
            output_dir = root / 'output' / track.stem
            output_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run([
                sys.executable, str(root / 'inference.py'),
                '--input_audio', str(track), '--output_folder', str(output_dir),
                '--vocals_only', *flags,
            ], cwd=root, check=True)


if __name__ == '__main__':
    main()
