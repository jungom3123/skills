import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins' / 'ebook-workflow'))

def brief():
    return dict(audience='입문 독자', topic='메모 정리', goal='질문을 만든다', execution_mode='simulation',
                length=dict(value=12000, unit='characters_including_spaces'))
