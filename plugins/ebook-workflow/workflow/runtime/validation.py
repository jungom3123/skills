"""Deterministic validation; semantic QA is a separate, evidenced agent task."""
import re
from .contracts import ROLES, KINDS

class ValidationError(ValueError):
    pass

def require(condition, reason):
    if not condition:
        raise ValidationError(reason)

def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,95}', value),
            'invalid identifier')
    require(value.upper() not in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(10)],
                                 *[f'LPT{i}' for i in range(10)]}, 'reserved identifier')
    return value

def fields(data, names):
    require(isinstance(data, dict), 'expected object')
    for name in names:
        require(name in data, f'missing {name}')

def text(value, name):
    require(isinstance(value, str) and bool(value.strip()), f'{name} must be nonempty text')
    return value.strip()

def validate_ref(ref):
    fields(ref, ('artifact_id','version','content_hash'))
    identifier(ref['artifact_id'])
    require(type(ref['version']) is int and ref['version'] > 0, 'invalid version')
    require(isinstance(ref['content_hash'],str) and
            re.fullmatch('[a-f0-9]{64}',ref['content_hash']), 'invalid SHA-256')

def validate_submission(data):
    fields(data, ('submission_id','book_id','run_id','task_id','attempt_id','files'))
    for key in ('submission_id','book_id','run_id','task_id','attempt_id'): identifier(data[key])
    require(isinstance(data['files'],list) and data['files'], 'empty submission')
    seen=set()
    for item in data['files']:
        fields(item, ('artifact_id','artifact_type','relative_path','content_hash','media_type'))
        identifier(item['artifact_id'])
        require(item['artifact_id'].lower() not in seen,'duplicate artifact id')
        seen.add(item['artifact_id'].lower())
        require(item['artifact_type'] in KINDS, 'unknown artifact type')
        text(item['relative_path'],'relative_path')
        require(item['media_type'] in ('application/json','text/markdown','text/plain'),'invalid media type')
        validate_ref(dict(artifact_id=item['artifact_id'], version=1, content_hash=item['content_hash']))
    return data

def validate_payload(kind, data):
    require(kind in KINDS, 'unknown payload')
    fields(data, ('schema_version',))
    require(data['schema_version']=='1.0','unsupported schema version')
    required={
        'persona_set':('personas',), 'interview_questions':('persona_id','questions','mode'),
        'interview_answers':('persona_id','transcript','mode'),
        'interview_record':('persona_id','persona_version','skill_version','data_type','transcript','findings','open_questions'),
        'interview_synthesis':('interview_refs','hypotheses','counterexamples'),
        'research_asset':('asset_id','title','source_url_or_path','access_status','evidence_locators','supported_claims','limitations','usage_rights'),
        'book_bible':('book_type','core','chapters'),
        'chapter_blueprint':('chapter_id','purpose','scope','exclusions','output_requirements'),
        'dependency_plan':('chapters',), 'chapter_draft':('chapter_id','blocks'),
        'handoff_summary':('chapter_id','source_ref','basis','summary_scope','covered_topics','introduced_terms','constraints_and_caveats','open_loops','unverified_items','read_more_refs'),
        'claim_register':('claims',), 'qa_report':('target_refs','verdict','rules','coverage','reviewer_task'),
        'integrated_manuscript':('chapter_refs','blocks'),
        'context_request':('requester_task','missing_information','why_needed','requested_refs_or_topics','blocking','max_scope','known_versions'),
        'change_request':('target_ref','reason','change_kind')}
    fields(data, required[kind])
    if kind in ('chapter_draft','integrated_manuscript'):
        require(isinstance(data['blocks'],list) and data['blocks'],'empty manuscript')
        ids=[]
        for block in data['blocks']:
            fields(block,('id','text','content_type'))
            identifier(block['id']); text(block['text'],'block text'); ids.append(block['id'])
            require(block['content_type'] in {'external_fact','procedure','author_view','author_experience','fiction','hypothetical_example','simulated_statement'},'content type')
        require(len(ids)==len(set(ids)),'duplicate block anchor')
    if kind=='handoff_summary':
        validate_ref(data['source_ref'])
        require(data['basis']=='observed' and data['summary_scope']=='own_chapter_only','handoff must describe own actual draft')
    return data
