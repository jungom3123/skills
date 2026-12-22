from .contracts import canonical, digest, uid, artifact_ref
from .validation import require,output_schema,payload_schema,ValidationError
from .naming import reservations

def check_budget(value,maximum):
    import math
    # Heuristic plus 25% headroom. Not an upper bound or a real tokenizer count.
    estimate=math.ceil(len(canonical(value))/2);budgeted=math.ceil(estimate*1.25)
    require(budgeted<=maximum,'context budget exceeded; select fields, split work, or record an explicit exception')
    return {'estimated_tokens':estimate,'budgeted_tokens':budgeted,'method':'utf8_bytes_div2_with_25_percent_headroom','uncertainty':'model tokenizer unavailable; may overestimate or underestimate','measured_tokens':None,
            'max_tokens':maximum,'scope':'project_managed_input_only','hidden_host_input':'unknown'}

def select_handoffs(selections,source):
    result=[]; seen=set()
    for selection in selections:
        key=selection['id']; require(key in source,'missing handoff')
        require(key not in seen,'duplicate handoff selection'); seen.add(key)
        fields=set(selection['fields'])|{'constraints_and_caveats','unverified_items'}
        require(fields<=source[key].keys(),'missing required handoff field')
        require(bool(selection.get('reason')),'selection reason required')
        payload={f:source[key][f] for f in sorted(fields)}
        require('selected_handoffs' not in payload and 'previous_summaries' not in payload,'nested summaries forbidden')
        result.append({'id':key,'payload':payload,'selection_reason':selection['reason'],'relationship':selection.get('relationship','explicit_selection')})
    return result

def source_slice(source,anchors):
    require(isinstance(anchors,list) and anchors and len(anchors)<=20,'bounded anchors required')
    indexed={b['id']:b for b in source.get('blocks',[])}
    require(set(anchors)<=indexed.keys(),'source anchor missing')
    return [indexed[key] for key in anchors]

def build_packet(c,task,role_text):
    details=task['details']; source={}; refs={}
    for ref in task['input_refs']:
        a=c.check_ref(ref)
        if a['artifact_type']=='handoff_summary':
            if task['role'] in ('editor','fact-checker'):
                continue
            require(a.get('handoff_ready') is True,'summary has not passed independent handoff QA')
            source_ref=c.read(ref)['source_ref']
            try:c.check_ref(source_ref)
            except ValidationError:
                equivalent=a.get('equivalent_source_ref')
                require(a['impact_status']=='reviewed_no_change' and equivalent and equivalent['artifact_id']==source_ref['artifact_id'],'summary source superseded without equivalence decision')
                c.check_ref(equivalent);c.check_ref(source_ref,allow_stale=True)
            source[a['artifact_id']]=c.read(ref); refs[a['artifact_id']]=ref
    selections=details.get('handoff_selections',[])
    selected=select_handoffs(selections,source)
    for item in selected:
        item['ref']=refs[item['id']]
        metadata=c.check_ref(item['ref'])
        if metadata.get('equivalent_source_ref'):item['equivalent_source_ref']=metadata['equivalent_source_ref']
        item['budget']=check_budget(item['payload'],600)
    selected_chapters={source[s['id']]['chapter_id'] for s in selected}
    require(set(details.get('requires_actual',[]))<=selected_chapters,'strong dependency handoff missing')
    source_slices=[]
    for spec in details.get('source_slices',[]):
        require(spec['ref'] in task['input_refs'],'slice is not an authorized input')
        source_slices.append({'ref':spec['ref'],'blocks':source_slice(c.read(spec['ref']),spec['anchors'])})
    packet={'schema_version':'1.0','packet_id':uid('PACKET'),'recipient_task':task['task_id'],'recipient_role':task['role'],
            'project_root':str(c.root),
            'run_id':c.state['run_id'],'attempt_id':task['attempt_id'],
            'book_id':c.state['brief']['book_id'],'policy_version':task['policy_version'],'input_snapshot':task['input_refs'],
            'instructions':role_text,'instruction_hash':digest(role_text.encode()),
            'book_core_slice':{k:c.state['brief'][k] for k in ('audience','topic','goal','book_type','language','length')},
            'task':details.get('task',{}),'selected_handoffs':selected,'source_slices':source_slices,
            'open_requests':task.get('request_refs',[]),'resolved_requests':details.get('resolved_requests',[]),
            'input_locations':[{'ref_id':f"{r['artifact_id']}@{r['version']}",'path':c.check_ref(r)['relative_path'],'kind':c.check_ref(r)['artifact_type']} for r in task['input_refs'] if c.check_ref(r)['artifact_type']!='handoff_summary' or task['role'] in ('editor','fact-checker')],
            'output_contract':task['output_types'],
            'output_schemas':{kind:output_schema(kind) for kind in task['output_types']},
            'request_schemas':{kind:payload_schema(kind) for kind in ('context_request','change_request')},
            'output_targets':[dict(a,next_version=c.state['artifacts'][c.state['latest'][a['artifact_id']]]['version']+1 if a['artifact_id'] in c.state['latest'] else 1) for a in task.get('expected_artifacts',[])],
            'output_patterns':task.get('output_patterns',{}),
            'output_reservations':reservations(c.state,task),
            'submission_dir':task['submission_dir'],'selection_log':selections,'full_manuscript_included':False}
    bibles=[a for a in c.state['artifacts'].values() if a['artifact_type']=='book_bible' and c.state['latest'].get(a['artifact_id'])==f"{a['artifact_id']}@{a['version']}"]
    if bibles and task['role'] in ('writer','editor','integrator','fact-checker'):
        bible=bibles[0];ref=artifact_ref(bible);core=c.read(ref)['core']
        require(isinstance(core,dict),'Book Bible core must be a bounded object')
        packet['book_core_slice']['bible']=core;packet['book_core_ref']=ref
    packet['planned_context_links']=details.get('planned_context_links',[])
    if task['role'] in ('research','fact-checker','editor'):
        packet['source_materials']=c.state.get('materials',[])
    packet['author_perspective_refs']=c.state['brief']['author_perspective_refs']
    if task['role']=='fact-checker':
        from .claim_cache import reusable_verdicts
        claims=[claim for ref in task['input_refs'] if c.check_ref(ref)['artifact_type']=='claim_register' for claim in c.read(ref)['claims']]
        sources=[ref for ref in task['input_refs'] if c.check_ref(ref)['artifact_type']=='research_asset']
        packet['reusable_verifications']=reusable_verdicts(c,claims,sources)
    packet['token_budget']=check_budget(packet,8000)
    return packet
