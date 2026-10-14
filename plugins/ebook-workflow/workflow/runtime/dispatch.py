from pathlib import Path
from datetime import datetime,timezone
from .context import build_packet
from .contracts import canonical,digest,now,uid
from .storage import atomic_write,safe_path
from .validation import require
from .budget import admit

PLUGIN_ROOT=Path(__file__).resolve().parents[2]

def slot_availability(state,role,host_child_capacity=None):
    policy=state['policy_snapshot']['concurrency']
    total=policy['max_active_subagents'];writers=policy.get('max_active_writers',4)
    require(type(total) is int and 1<=total<=8,'invalid total subagent policy limit')
    require(type(writers) is int and 1<=writers<=4,'invalid writer policy limit')
    if host_child_capacity is not None:
        require(type(host_child_capacity) is int and host_child_capacity>0,'invalid host capacity')
    effective=min(total,host_child_capacity) if host_child_capacity is not None else total
    active=[t for t in state['tasks'].values() if t.get('dispatch_state') in ('intent','spawned','interrupt_requested')]
    active_writers=sum(t['role']=='writer' for t in active)
    reason='no host slot available' if len(active)>=effective else ('no writer slot available' if role=='writer' and active_writers>=writers else None)
    return {'allowed':reason is None,'reason':reason,'policy_total':total,'effective_total':effective,
            'max_active_writers':writers,'active_total':len(active),'active_writers':active_writers,
            'host_child_capacity':host_child_capacity}

def prepare_dispatch(c,task_id,host_child_capacity=None):
    require(type(host_child_capacity) is int and host_child_capacity>0,'verified host_child_capacity is required')
    with c.transaction('reserve host dispatch'):
        require(c.state['status']=='running','run not running')
        task=c.state['tasks'][task_id]
        require(task['status']=='running','task not dispatchable')
        if task.get('not_before'):
            require(datetime.now(timezone.utc)>=datetime.fromisoformat(task['not_before']),'technical retry backoff pending')
        if task.get('dispatch_state'):
            require(task['dispatch_state']=='intent','task already dispatched')
            raw=safe_path(c.root,task['packet_path']).read_bytes()
            require(digest(raw)==task['packet_hash'],'packet changed')
            import json
            packet=json.loads(raw)
        else:
            slots=slot_availability(c.state,task['role'],host_child_capacity)
            require(slots['allowed'],slots['reason'])
            elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(c.state['created_at'])).total_seconds()-c.state.get('paused_seconds',0)
            c.state['usage']['seconds']=max(elapsed,c.state['usage']['seconds'])
            admission=admit(c.state['usage'],{}, {'attempts':1},essential=task['role'] in ('editor','fact-checker','publisher','integrator'),policy=c.state['policy_snapshot']['resources'])
            require(admission['allowed'],'resource budget exhausted: '+','.join(admission['exceeded']))
            common=(PLUGIN_ROOT/'workflow'/'roles'/'common.md').read_text(encoding='utf-8')
            role=(PLUGIN_ROOT/'workflow'/'roles'/f"{task['role']}.md").read_text(encoding='utf-8')
            if task['role'] in ('interview','research'):
                skill='interview' if task['role']=='interview' else 'research-asset'
                role+='\n'+(PLUGIN_ROOT/'skills'/skill/'SKILL.md').read_text(encoding='utf-8')
            if task['role']=='interview' and task['details'].get('mode') not in ('persona_design','synthesis'):
                persona=task['details'].get('task',{}).get('persona',{})
                require(persona.get('persona_id'),'individual persona required')
                for ref in task['input_refs']:
                    data=c.read(ref)
                    require(data.get('persona_id')==persona['persona_id'],'cross-persona input rejected')
            task['policy_version']=c.state['policy_snapshot'].get('policy_id','1.0')
            packet=build_packet(c,task,common+'\n'+role)
            path=f"books/{c.state['brief']['book_id']}/context/{packet['packet_id']}.json"
            raw=canonical(packet); atomic_write(safe_path(c.root,path),raw)
            task.update(dispatch_state='intent',lease_id=uid('LEASE'),packet_path=path,packet_hash=digest(raw),instruction_hash=packet['instruction_hash'],reserved_at=now(),dispatch_limits=slots,dispatch_policy_hash=c.state['policy_hash'])
            c.state['usage']['attempts']+=1
        return {'task_id':task_id,'lease_id':task['lease_id'],'packet':packet,'packet_path':str(c.root/task['packet_path']),
                'packet_hash':task['packet_hash'],'spawn':{'task_name':task_id.lower().replace('-','_'),'fork_turns':'none'},
                'host_call_required':'collaboration.spawn_agent','host_capacity':host_child_capacity,
                'dispatch_limits':task.get('dispatch_limits')}

def record_spawn(c,task_id,agent_id):
    require(isinstance(agent_id,str) and agent_id,'agent id required')
    with c.transaction('record host spawn'):
        task=c.state['tasks'][task_id]
        require(task.get('dispatch_state')=='intent','no reserved dispatch')
        require(not any(t.get('agent_id')==agent_id for t in c.state['tasks'].values()),'agent id already assigned')
        task.update(agent_id=agent_id,dispatch_state='spawned',started_at=now())

def record_terminal(c,agent_id,status,evidence):
    require(status in ('completed','failed','cancelled'),'host terminal status required')
    require(isinstance(evidence,str) and evidence.strip(),'host evidence required')
    with c.transaction('host terminal observation'):
        matches=[t for t in c.state['tasks'].values() if t.get('agent_id')==agent_id]
        require(len(matches)==1,'unknown host agent')
        task=matches[0]; require(task.get('dispatch_state')=='spawned','agent not active')
        task.update(dispatch_state='terminal',host_status=status,terminal_evidence=evidence,ended_at=now())

def reconcile_dispatch(c,task_id,evidence):
    require(isinstance(evidence,str) and len(evidence.strip())>=20,'host absence/reconciliation evidence required')
    with c.transaction('reconcile failed spawn'):
        task=c.state['tasks'][task_id]
        require(task.get('dispatch_state')=='intent' and not task.get('agent_id'),'only unbound intent can be released')
        task.setdefault('dispatch_history',[]).append({'packet_hash':task['packet_hash'],'lease_id':task['lease_id'],'evidence':evidence,'at':now()})
        for key in ('dispatch_state','lease_id','packet_path','packet_hash'):task.pop(key,None)

def record_usage(c,searches,kind,essential=False):
    require(type(searches) is int and searches>=0 and kind=='reserve_search','invalid search reservation')
    with c.transaction('search reservation'):
        admission=admit(c.state['usage'],{}, {'searches':searches},essential=essential,policy=c.state['policy_snapshot']['resources'])
        require(admission['allowed'],'search budget reserved for essential QA or exhausted')
        c.state['usage']['searches']+=searches
        c.state['decisions'].append({'at':now(),'searches_reserved':searches,'observability':'orchestrator_mediated_only'})
    return admission
