import json
from pathlib import Path

def baseline():
    return json.loads((Path(__file__).resolve().parents[1]/'policies'/'baseline.json').read_text(encoding='utf-8'))
