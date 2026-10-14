import copy
import math
from .contracts import uid, SCHEMA_VERSION
from .validation import require, text, identifier

def normalize_brief(data):
    require(isinstance(data,dict),'brief must be object')
    result={k:text(data.get(k),k) for k in ('audience','topic','goal')}
    length=data.get('length',{})
    require(isinstance(length,dict),'length must be object')
    value=length.get('value')
    require(type(value) in (int,float) and math.isfinite(value) and value>0,'invalid length')
    require(length.get('unit') in {'characters_including_spaces','characters_excluding_spaces','words','pages'},'unsupported length unit')
    tolerance=length.get('tolerance_ratio',.1)
    require(type(tolerance) in (int,float) and 0<=tolerance<1,'invalid tolerance')
    book_type=data.get('book_type')
    if book_type is None:
        book_type='fiction' if any(x in result['topic'] for x in ('소설','fiction')) else ('essay' if '에세이' in result['topic'] else 'practical')
        origin='inferred_from_topic'
    else: origin='provided'
    require(book_type in {'practical','essay','fiction','mixed'},'unknown book type')
    result.update(schema_version=SCHEMA_VERSION,book_id=identifier(data.get('book_id',uid('BOOK'))),
                  execution_mode=data.get('execution_mode','live'),
                  language=text(data.get('language','ko'),'language'),book_type=book_type,
                  length=dict(value=value,unit=length['unit'],tolerance_ratio=tolerance),
                  input_artifact_refs=copy.deepcopy(data.get('input_artifact_refs',[])),
                  author_perspective_refs=copy.deepcopy(data.get('author_perspective_refs',[])),
                  outputs=['docx','pdf'],decisions={'book_type':origin,'language':'provided' if 'language' in data else 'default_ko',
                  'length_tolerance':'provided' if 'tolerance_ratio' in length else 'default_10_percent'})
    require(result['execution_mode'] in ('live','simulation'),'invalid execution mode')
    return result
