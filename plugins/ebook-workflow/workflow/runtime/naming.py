"""Central artifact identities: <TYPE>-<SCOPE>[-<QUALIFIER>][-<nnn>]. Agents never choose ids."""
import re
from .contracts import KINDS
from .validation import require, identifier

KIND_PREFIX={kind:kind.upper().replace('_','-') for kind in KINDS}
VARIABLE_KINDS={'research_asset','context_request','change_request'}
SINGLETON_KINDS={'persona_set','interview_synthesis','book_bible','dependency_plan','integrated_manuscript'}
ROLE_QA_VARIANT={'editor':'EDITOR','fact-checker':'FACT','integrator':'STRUCTURE','publisher':'PUBLICATION'}

def scope_of(task):
    details=task.get('details',{}); assignment=details.get('task',{})
    chapter=details.get('chapter_id') or assignment.get('chapter_id')
    persona=assignment.get('persona',{}).get('persona_id')
    return chapter or persona or 'BOOK'

def qa_variant(task):
    return task.get('details',{}).get('qa_variant') or ROLE_QA_VARIANT.get(task['role'],'QA')

def expected_outputs(task):
    """Fixed-count outputs only; variable kinds are checked against variable_prefix at submission."""
    result=[]; scope=scope_of(task); details=task.get('details',{})
    for kind in task['output_types']:
        if kind in VARIABLE_KINDS: continue
        parts=[KIND_PREFIX[kind]]
        if kind not in SINGLETON_KINDS: parts.append(scope)
        if kind in ('interview_questions','interview_answers'):
            mode=details.get('task',{}).get('mode')
            require(mode in ('Q','A','F','R'),'interview stage required for output identity')
            parts.append('INITIAL' if mode in ('Q','A') else 'FOLLOWUP')
        if kind=='qa_report':
            parts.append(qa_variant(task))
            if details.get('qa_index') is not None: parts.append(f"{int(details['qa_index']):03d}")
        result.append({'artifact_id':identifier('-'.join(parts)),'artifact_type':kind})
    return result

def variable_prefix(kind,task):
    require(kind in VARIABLE_KINDS,'not a variable output kind')
    scope=scope_of(task) if kind=='research_asset' else task['task_id']
    return f"{KIND_PREFIX[kind]}-{scope}-"

def check_variable_ids(prefix,ids,own=(),registered=()):
    """Ids are prefix+NNN; together with already registered ids they run contiguously from 001.
    A task resubmits every variable artifact it already owns and never takes another task's number."""
    numbers={}
    for value in ids:
        match=re.fullmatch(re.escape(prefix)+r'([0-9]{3})',value)
        require(match,f'artifact id must follow {prefix}NNN')
        numbers[value]=int(match.group(1))
    require(set(own)<=set(ids),'revision must resubmit every registered variable artifact')
    require(not (set(ids)-set(own))&(set(registered)-set(own)),'variable artifact id belongs to another task')
    all_numbers=set(numbers.values())|{int(value[len(prefix):]) for value in registered}
    require(all_numbers==set(range(1,len(all_numbers)+1)),f'{prefix}NNN ids must be contiguous from 001')
    return sorted(numbers.values())

def reservations(state,task):
    """What a (re)dispatched agent must know about variable ids: keep its own, continue the numbering."""
    result={}
    for kind,prefix in task.get('output_patterns',{}).items():
        registered=[aid for aid in state['latest'] if aid.startswith(prefix)]
        own=sorted({a['artifact_id'] for a in state['artifacts'].values() if a['task_id']==task['task_id'] and a['artifact_type']==kind}) if kind=='research_asset' else []
        numbers=[int(aid[len(prefix):]) for aid in registered]
        result[kind]={'prefix':prefix,'must_include':own,'next_number':max(numbers,default=0)+1}
    return result
