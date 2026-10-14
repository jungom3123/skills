from .contracts import canonical, digest, uid, artifact_ref
from .validation import require

def check_budget(value,maximum):
    # A deliberately conservative byte proxy, not a measured tokenizer count.
    estimate=len(canonical(value))
    require(estimate<=maximum,'context budget exceeded; select fields, split work, or record an explicit exception')
    return {'estimated_tokens':estimate,'method':'utf8_bytes_conservative_proxy','measured_tokens':None,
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
        result.append({'id':key,'payload':payload,'selection_reason':selection['reason']})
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
            require(a.get('handoff_ready') is True,'summary has not passed independent handoff QA')
            source[a['artifact_id']]=c.read(ref); refs[a['artifact_id']]=ref
    selections=details.get('handoff_selections',[])
    selected=select_handoffs(selections,source)
    for item in selected:
        item['ref']=refs[item['id']]
        item['budget']=check_budget(item['payload'],600)
    selected_chapters={source[s['id']]['chapter_id'] for s in selected}
    require(set(details.get('requires_actual',[]))<=selected_chapters,'strong dependency handoff missing')
    source_slices=[]
    for spec in details.get('source_slices',[]):
        require(spec['ref'] in task['input_refs'],'slice is not an authorized input')
        source_slices.append({'ref':spec['ref'],'blocks':source_slice(c.read(spec['ref']),spec['anchors'])})
    packet={'schema_version':'1.0','packet_id':uid('PACKET'),'recipient_task':task['task_id'],'recipient_role':task['role'],
            'book_id':c.state['brief']['book_id'],'policy_version':'1.0','input_snapshot':task['input_refs'],
            'instructions':role_text,'instruction_hash':digest(role_text.encode()),
            'book_core_slice':{k:c.state['brief'][k] for k in ('audience','topic','goal','book_type','language','length')},
            'task':details.get('task',{}),'selected_handoffs':selected,'source_slices':source_slices,
            'authorized_input_refs':task['input_refs'],'output_contract':task['output_types'],
            'submission_dir':task['submission_dir'],'selection_log':selections,'full_manuscript_included':False}
    packet['token_budget']=check_budget(packet,8000)
    return packet
