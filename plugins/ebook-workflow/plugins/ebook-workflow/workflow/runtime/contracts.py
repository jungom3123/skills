"""Versioned JSON contracts and shared serialization primitives."""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

SCHEMA_VERSION = '1.0'
ROLES = {'interview', 'research', 'architect', 'writer', 'fact-checker',
         'editor', 'integrator', 'publisher'}
ROLE_OUTPUTS = {
    'interview':{'persona_set','interview_questions','interview_answers','interview_record','interview_synthesis'},
    'research':{'research_asset'},'architect':{'book_bible','chapter_blueprint','dependency_plan'},
    'writer':{'chapter_draft','handoff_summary','claim_register'},'fact-checker':{'qa_report','research_asset'},
    'editor':{'qa_report'},'integrator':{'integrated_manuscript','qa_report'},'publisher':{'qa_report'}}
KINDS = {'persona_set', 'interview_questions', 'interview_answers', 'interview_record',
         'interview_synthesis', 'research_asset', 'book_bible', 'chapter_blueprint',
         'dependency_plan', 'chapter_draft', 'handoff_summary', 'claim_register',
         'qa_report', 'integrated_manuscript', 'context_request', 'change_request'}

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def uid(prefix):
    return f'{prefix}-{uuid4().hex}'

def now():
    return datetime.now(timezone.utc).isoformat()

def ref_key(ref):
    return f"{ref['artifact_id']}@{ref['version']}"

def artifact_ref(artifact):
    return {k: artifact[k] for k in ('artifact_id', 'version', 'content_hash')}
