"""Shared paths, deterministic text normalization, and integer scoring."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_FONT = ROOT / 'assets/Pretendard-Regular.ttf'
DATASET = Path(os.environ.get('KATFISH_DATASET', ROOT / 'data/katfish'))
MAX_CHARS = 500
MEASUREMENT_PUA = 0xF0000
WHITESPACE = ''.join(chr(i) for i in range(0x110000) if chr(i).isspace())


def preprocess(text, cmap):
    """Collapse/strip, normalize ASCII digits, filter cmap, truncate, pad."""
    text = ' '.join(text.split())
    text = ''.join('0' if '0' <= c <= '9' else c for c in text)
    text = ''.join(c for c in text if ord(c) in cmap)[:MAX_CHARS]
    return ' ' + text + ' '


def integer_score(text, weights):
    return sum(weights.get(text[i:i + n], 0)
               for n in (2, 3, 4) for i in range(len(text) - n + 1))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
