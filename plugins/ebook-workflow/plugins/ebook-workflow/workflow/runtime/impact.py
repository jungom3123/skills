from .contracts import ref_key, artifact_ref, now
from .validation import require

def affected_consumers(ref,artifacts):
    pending=[ref_key(ref)]; found=set()
    while pending:
        key=pending.pop()
        for candidate,a in artifacts.items():
            if candidate not in found and any(ref_key(r)==key for r in a.get('input_refs',[])):
                found.add(candidate); pending.append(candidate)
    return sorted(found)

def apply_impact(c,old,new,kind,reason):
    require(kind in ('meaning_changed','equivalent'),'invalid impact decision')
    require(isinstance(reason,str) and len(reason.strip())>=10,'impact rationale required')
    with c.transaction('change impact'):
        c.check_ref(old,allow_stale=True); c.check_ref(new)
        require(old['artifact_id']==new['artifact_id'] and new['version']>old['version'],'replacement must be newer same artifact')
        affected=affected_consumers(old,c.state['artifacts'])
        for key in affected:
            a=c.state['artifacts'][key]
            a['impact_status']='affected' if kind=='meaning_changed' else 'reviewed_no_change'
            if kind=='meaning_changed': a['validity_status']='stale'; a['handoff_ready']=False
            else:
                if new not in a['input_refs']:a['input_refs'].append(new)
                if a['artifact_type']=='handoff_summary':
                    import json
                    from .storage import safe_path
                    payload=json.loads(safe_path(c.root,a['relative_path']).read_bytes())
                    if payload['source_ref']['artifact_id']==new['artifact_id']:
                        a['equivalent_source_ref']=new
        c.state['decisions'].append({'at':now(),'old':old,'new':new,'kind':kind,'reason':reason,'affected':affected})
        # A byte change always invalidates output approval, even if meaning is equivalent.
        c.state['release']=None
        if c.state['status'] in ('ready_for_final_review','completed'): c.state['status']='running'
    return affected
