"""JSON CLI for the Claude Code Orchestrator session. No model calls are hidden here."""
import argparse
import importlib.util
import os
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.validation import ValidationError,require
from workflow.runtime.contracts import canonical,uid
from workflow.runtime.dispatch import prepare_dispatch,record_spawn,record_terminal,reconcile_dispatch,record_usage
from workflow.runtime.flow import next_work,advance_phase,record_failure,resolve_requests
from workflow.runtime.impact import apply_impact
from workflow.runtime.context import source_slice,check_budget
from workflow.runtime.storage import safe_path,atomic_write

def preflight(root):
    return {'python':sys.version.split()[0],'project_root':str(Path(root).resolve()),
            'libraries':{m:importlib.util.find_spec(m) is not None for m in ('docx','pypdf')},
            'poppler':shutil.which('pdftoppm'),'libreoffice':shutil.which('soffice'),
            'word_candidate':Path('C:/Program Files/Microsoft Office/root/Office16/WINWORD.EXE').exists(),
            'host_adapter':'Claude Code Agent tool required; not callable from Python',
            'max_concurrent_subagents_env':int(os.environ['CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS']) if os.environ.get('CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS','').isdigit() else None,
            'subagent_spawn_depth_env':int(os.environ['CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH']) if os.environ.get('CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH','').isdigit() else None,
            'context_isolation':'fresh_subagent_context_by_default; never fork','role_file_access':'tool_allowlist_per_agent_plus_coordinator_detection',
            'monetary_cost':'unknown','global_settings_modified':False}

def execute(command,root,data):
    if command=='preflight': return preflight(root)
    c=Coordinator(root)
    if command=='start': return c.start(data)
    if command=='status': return c.recover()
    c.recover()
    if command in ('pause','resume'): return c.set_status('paused' if command=='pause' else 'running',data.get('reason','user request'))
    if command=='issue': return c.issue(**data)
    if command=='next': return next_work(c,data.get('host_child_capacity'))
    if command=='dispatch': return prepare_dispatch(c,data['task_id'],data.get('host_child_capacity'))
    if command=='record-spawn': record_spawn(c,data['task_id'],data['agent_id']); return {'recorded':True}
    if command=='record-terminal': record_terminal(c,data['agent_id'],data['status'],data['evidence']); return {'recorded':True}
    if command=='reconcile': reconcile_dispatch(c,data['task_id'],data['evidence']);return {'reconciled':True}
    if command=='reserve-search': return record_usage(c,data['count'],'reserve_search',data.get('essential',False))
    if command=='submit': return c.accept(data)
    if command=='advance': return {'phase':advance_phase(c)}
    if command=='fail': return record_failure(c,data['task_id'],data['failure'])
    if command=='resolve-requests':return resolve_requests(c,data['task_id'],data.get('additional_refs',[]),data['reason'])
    if command=='revise':
        require(c.state['status'] in ('ready_for_final_review','completed'),'revision requires a release')
        with c.transaction('user revision request'):
            c.state['status']='running'; c.state['phase']='writing'; c.state['release']=None
            c.state['decisions'].append({'revision_request':data})
        return {'status':'running','next':'Record targeted failure/revision on affected writing tasks, then apply change impact.'}
    if command=='impact': return apply_impact(c,data['old_ref'],data['new_ref'],data['kind'],data['reason'])
    if command=='request-context':
        task=c.state['tasks'][data['task_id']]; require(data['ref'] in task['input_refs'],'request outside authorized inputs; route to Orchestrator for a new task')
        c.check_ref(data['ref'])
        from workflow.runtime.contracts import digest
        cache_key=digest(canonical({'ref':data['ref'],'anchors':data['anchors']}))
        if cache_key in c.state.get('context_cache',{}):
            cached=c.state['context_cache'][cache_key]
            require(not check_budget({k:v for k,v in cached.items() if k!='budget'},data.get('max_tokens',2000))['exceeded'],'context budget exceeded; request fewer anchors or raise max_tokens')
            return cached
        result={'ref':data['ref'],'blocks':source_slice(c.read(data['ref']),data['anchors']),'reason':data['reason']}
        result['budget']=check_budget(result,data.get('max_tokens',2000))
        require(not result['budget']['exceeded'],'context budget exceeded; request fewer anchors or raise max_tokens')
        with c.transaction('context request'):
            c.state['decisions'].append({'context_request':data,'response':result})
            c.state.setdefault('context_cache',{})[cache_key]=result
        return result
    if command=='publish':
        from workflow.runtime.flow import artifacts
        from workflow.runtime.contracts import artifact_ref
        from workflow.runtime.publishing import freeze_manuscript,publish
        require(c.state['phase']=='publication','publication phase required')
        candidates=artifacts(c,'integrated_manuscript'); require(len(candidates)==1,'one integrated manuscript required')
        ref=artifact_ref(candidates[0]); frozen=freeze_manuscript(c.read(ref),ref)
        output=safe_path(c.root,f"books/{c.state['brief']['book_id']}/releases/{uid('CANDIDATE')}")
        from workflow.runtime.release import register_render
        return register_render(c,publish(frozen,output,data.get('renderer','word'),c.root))
    if command=='review':
        from workflow.runtime.release import prepare_release
        return prepare_release(c,data['render'],data['page_reviews'])
    if command=='approve':
        from workflow.runtime.release import approve_release
        return approve_release(c,data)
    raise ValidationError('unknown command')

def main(argv=None):
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'): stream.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['preflight','start','status','pause','resume','issue','next','dispatch','record-spawn','record-terminal','reconcile','reserve-search','submit','advance','fail','resolve-requests','request-context','impact','publish','review','revise','approve'])
    parser.add_argument('--project-root',required=True)
    parser.add_argument('--payload',help='UTF-8 JSON input file, or - for stdin')
    parser.add_argument('--output',help='Optional JSON result file')
    args=parser.parse_args(argv)
    try:
        data=json.loads(sys.stdin.read() if args.payload=='-' else Path(args.payload).read_text(encoding='utf-8-sig')) if args.payload else {}
        result=execute(args.command,args.project_root,data)
        raw=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
        if args.output: atomic_write(Path(args.output),raw.encode('utf-8'))
        print(raw); return 0
    except (ValidationError,KeyError,ValueError,OSError,ImportError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc)},ensure_ascii=False),file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
