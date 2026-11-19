import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins' / 'ebook-workflow'))

def brief():
    return dict(audience='입문 독자', topic='메모 정리', goal='질문을 만든다', execution_mode='simulation',
                length=dict(value=12000, unit='characters_including_spaces'))


def bible_payload(chapters=('CH01','CH02'),book_type='practical'):
    core=dict(reader_start='메모는 쌓이는데 질문은 없는 독자',reader_outcome='하루 메모에서 질문 하나를 만든다',through_line='한 사람의 일주일치 메모',
              voice={'register':'해요체','stance':'옆에서 같이 해 보는 선배','rhythm':'짧은 문장, 문단 하나에 생각 하나','avoid':['면책 반복','출처 나열'],'sample':'오늘 메모를 펴 볼까요. 세 줄이면 충분해요.'})
    return dict(schema_version='1.0',book_type=book_type,core=core,chapters=list(chapters),
                outline=[dict(chapter_id=cid,title=f'{cid} 제목',keywords=['핵심어'],storyline=f'{cid} 스토리라인') for cid in chapters])


def realistic_blueprint(cid):
    """Korean field sizes a real architect produces; used to check packet budgets."""
    long=lambda label:(label+' 설명 문장이 이어진다. 독자가 이 절에서 무엇을 보고 무엇을 배우는지 구체적으로 적는다. ')*2
    section=lambda n:dict(section_id=f'{cid}-S{n:02d}',title=f'{n}번째 절의 제목은 이렇게 길어질 수 있다',purpose=long('목적'),keywords=['키워드 하나','키워드 둘','키워드 셋'],storyline=long('절 스토리라인'))
    payload=blueprint_payload(cid)
    payload.update(title='장 제목도 실제 책처럼 길게 쓴다',purpose=long('장 목적'),scope=long('범위'),exclusions=[long('제외')],output_requirements=[long('산출물')],
                   keywords=['장 키워드 하나','장 키워드 둘','장 키워드 셋','장 키워드 넷'],
                   storyline={'hook':long('도입 장면'),'beats':[long('전개 하나'),long('전개 둘'),long('전개 셋'),long('전개 넷')],'payoff':long('마무리')},
                   sections=[section(n) for n in range(1,7)])
    return payload


def blueprint_payload(cid):
    return dict(schema_version='1.0',chapter_id=cid,title=f'{cid} 제목',purpose='fixture',scope='own chapter',exclusions=[],output_requirements=['draft'],
                keywords=['핵심어'],storyline={'hook':'장면으로 시작','beats':['전개 하나','전개 둘'],'payoff':'독자가 얻는 것'},
                sections=[dict(section_id=f'{cid}-S01',title='절 하나',purpose='p',keywords=['k'],storyline='s'),
                          dict(section_id=f'{cid}-S02',title='절 둘',purpose='p',keywords=['k'],storyline='s')])
