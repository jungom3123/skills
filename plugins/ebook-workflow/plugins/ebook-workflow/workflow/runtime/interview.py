from .validation import require, fields, validate_payload

TOPICS={'situation','problem','attempts','priority','knowledge','constraints','materials','success'}

def validate_interview(record,persona):
    validate_payload('interview_record',record)
    require(record['persona_id']==persona['persona_id'],'persona mismatch')
    require(record['data_type']=='simulated_interview','simulation label missing')
    require(isinstance(record['transcript'],list) and record['transcript'],'empty transcript')
    turns={t['turn_id']:t for t in record['transcript']}
    require(len(turns)==len(record['transcript']),'duplicate turn')
    require(TOPICS<={t['topic'] for t in turns.values()},'eight interview domains required')
    for turn in turns.values():
        fields(turn,('question','answer','topic','turn_id'))
        require(bool(turn['question']) and bool(turn['answer']),'missing dialogue')
    require(isinstance(record['findings'],list) and record['findings'],'findings missing')
    for finding in record['findings']:
        fields(finding,('evidence_type','validation_status','evidence_turn_ids','finding_id','problem'))
        require(finding['evidence_type']=='simulated_statement' and finding['validation_status']=='hypothesis','simulated statement cannot become verified fact')
        require(bool(finding['evidence_turn_ids']) and set(finding['evidence_turn_ids'])<=turns.keys(),'unknown evidence turn')
    return record

def can_synthesize(records):
    return len(records)==10 and len({r.get('persona_id') for r in records})==10 and all(r.get('valid') is True for r in records)
