"""Explicit phase gates and work proposals; model execution stays in the host."""
import copy
from .contracts import artifact_ref,ref_key,uid,now
from .validation import require
from .scheduler import ready_chapters,validate_graph
from .interview import validate_interview,can_synthesize
from .quality import evaluate_gates,approve_handoff,review_coverage,editorial_requirements,validate_fact_report,OUTLINE_RULES
from .retry import decide_retry
from .storage import safe_path

PHASES=['persona_design','interview','synthesis','architecture','research','writing','integration','review','publication']

def artifacts(c,kind):
    return [a for a in c.state['artifacts'].values() if a['artifact_type']==kind and a['validity_status']=='accepted'
            and a['impact_status'] in ('clean','reviewed_no_change') and c.state['latest'].get(a['artifact_id'])==ref_key(a)]

def checked_records(c):
    sets=artifacts(c,'persona_set')
    require(len(sets)==1,'one persona set required')
    personas={p['persona_id']:p for p in c.read(artifact_ref(sets[0]))['personas']}
    results=[]
    for a in artifacts(c,'interview_record'):
        data=c.read(artifact_ref(a)); validate_interview(data,personas.get(data['persona_id'],{}))
        task=c.state['tasks'][a['task_id']]
        chain=task['details'].get('interview_chain',[])
        require(len(chain)==3,'separate question/response/followup stages required')
        chain_tasks=[c.state['tasks'][t] for t in chain]+[task]
        require(all(t.get('agent_id') and t.get('host_status')=='completed' for t in chain_tasks),'interview live execution evidence missing')
        require(len({t['agent_id'] for t in chain_tasks})==4,'interview stages require separate executions')
        qa=[c.read(artifact_ref(q)) for q in artifacts(c,'qa_report') if q['producer_role']=='editor' and artifact_ref(a) in c.read(artifact_ref(q))['target_refs']]
        if qa: evaluate_gates(qa,{'persona_consistency','simulation_labels','domain_coverage','independence'})
        results.append({'persona_id':data['persona_id'],'valid':bool(qa)})
    return results

def _blueprints(c,chapters):
    return [a for a in artifacts(c,'chapter_blueprint') if c.read(artifact_ref(a))['chapter_id'] in chapters]

def _qa(c,target,role):
    return [c.read(artifact_ref(q)) for q in artifacts(c,'qa_report') if q['producer_role']==role and artifact_ref(target) in c.read(artifact_ref(q))['target_refs']]

def phase_ready(c):
    require(not any(t['status']=='blocked' and t.get('request_refs') for t in c.state['tasks'].values()),'unresolved context/change requests')
    phase=c.state['phase']
    if phase=='persona_design':
        sets=artifacts(c,'persona_set'); require(len(sets)==1,'persona set pending')
        people=c.read(artifact_ref(sets[0]))['personas']
        require(len(people)==10 and len({p['persona_id'] for p in people})==10,'exactly ten unique personas required')
    elif phase=='interview': require(can_synthesize(checked_records(c)),'ten independently executed and reviewed interviews required')
    elif phase=='synthesis': require(len(artifacts(c,'interview_synthesis'))==1,'synthesis pending')
    elif phase=='architecture':
        require(len(artifacts(c,'book_bible'))==1 and len(artifacts(c,'dependency_plan'))==1,'architecture incomplete')
        graph=c.read(artifact_ref(artifacts(c,'dependency_plan')[0]))['chapters']; validate_graph(graph)
        bible=c.read(artifact_ref(artifacts(c,'book_bible')[0]))
        require(bible['chapters']==[p['chapter_id'] for p in graph],'Book Bible and dependency plan chapter order differ')
        current=_blueprints(c,bible['chapters'])
        require({c.read(artifact_ref(a))['chapter_id'] for a in current}=={p['chapter_id'] for p in graph},'blueprint coverage mismatch')
        plan=artifacts(c,'dependency_plan')[0]
        targets={ref_key(a) for a in artifacts(c,'book_bible')+current+[plan]}
        qa=[r for r in _qa(c,plan,'editor') if targets<={ref_key(x) for x in r['target_refs']}]
        require(qa,'outline editorial QA pending')
        evaluate_gates(qa,OUTLINE_RULES)
    elif phase=='research':
        chapters=c.read(artifact_ref(artifacts(c,'book_bible')[0]))['chapters']
        covered={c.state['tasks'][a['task_id']]['details'].get('chapter_id') for a in artifacts(c,'research_asset')}
        require(set(chapters)<=covered,'chapter research dispositions pending')
    elif phase=='writing':
        graph=c.read(artifact_ref(artifacts(c,'dependency_plan')[0]))['chapters']
        ready={c.read(artifact_ref(a))['chapter_id'] for a in artifacts(c,'handoff_summary') if a.get('handoff_ready')}
        require(ready=={p['chapter_id'] for p in graph},'chapter handoff QA incomplete')
        assets={c.read(artifact_ref(a))['asset_id']:c.read(artifact_ref(a)) for a in artifacts(c,'research_asset')}
        rules,scores=editorial_requirements(c.state['brief']['book_type'],'chapter')
        for draft in artifacts(c,'chapter_draft'):
            evaluate_gates(_qa(c,draft,'editor'),rules,scores)
            registers=[c.read(r)['claims'] for r in c.state['tasks'][draft['task_id']]['output_refs'] if c.check_ref(r)['artifact_type']=='claim_register']
            require(registers,'claim register missing')
            reports=_qa(c,draft,'fact-checker');require(reports,'fact review missing')
            from .claim_cache import reusable_verdicts
            source_refs=[artifact_ref(a) for a in artifacts(c,'research_asset')]
            for report in reports: validate_fact_report(c.read(artifact_ref(draft)),registers[0],report,assets,reusable_verdicts(c,registers[0],source_refs))
    elif phase=='integration':
        require(len(artifacts(c,'integrated_manuscript'))==1,'integration pending')
        from .integration import validate_integration
        graph=c.read(artifact_ref(artifacts(c,'dependency_plan')[0]))['chapters']
        drafts={c.read(artifact_ref(a))['chapter_id']:a for a in artifacts(c,'chapter_draft')}
        require(set(drafts)=={p['chapter_id'] for p in graph},'draft chapter coverage mismatch')
        ordered=[(artifact_ref(drafts[p['chapter_id']]),c.read(artifact_ref(drafts[p['chapter_id']]))) for p in graph]
        validate_integration(c.read(artifact_ref(artifacts(c,'integrated_manuscript')[0])),ordered)
    elif phase=='review':
        manuscript=artifacts(c,'integrated_manuscript')[0]; ref=artifact_ref(manuscript)
        qa=_qa(c,manuscript,'editor'); evaluate_gates(qa,*editorial_requirements(c.state['brief']['book_type'],'final'))
        require(review_coverage(ref,[b['id'] for b in c.read(ref)['blocks']],qa)['complete'],'full editorial review missing')
    else: require(False,'publication advances only through render and human approval')
    return True

def advance_phase(c):
    with c.transaction('advance phase'):
        require(c.state['status']=='running','run not running'); phase_ready(c)
        c.state['phase']=PHASES[PHASES.index(c.state['phase'])+1]
    return c.state['phase']

def next_work(c,host_child_capacity=None):
    from .dispatch import slot_availability
    c.recover(); require(c.state.get('status')=='running','run not running')
    for t in list(c.state['tasks'].values()):
        if t.get('dispatch_state') in ('intent','spawned','interrupt_requested') or t['status'] in ('cancelled','failed','blocked','retired'): continue
        changed=any(c.state['latest'].get(r['artifact_id'])!=ref_key(r) for r in t['input_refs'])
        affected=any(c.state['artifacts'][ref_key(r)]['impact_status'] not in ('clean','reviewed_no_change') for r in t.get('output_refs',[]))
        if t.get('output_refs') and all(c.state['artifacts'][ref_key(r)]['impact_status']=='reviewed_no_change' for r in t['output_refs']):continue
        if changed or affected:
            bibles=artifacts(c,'book_bible');chapters=c.read(artifact_ref(bibles[0]))['chapters'] if bibles else None
            cid=t['details'].get('chapter_id')
            if cid and chapters is not None and cid not in chapters:
                with c.transaction('retire task of a removed chapter'):c.state['tasks'][t['task_id']]['status']='retired'
                continue
            dynamic=None
            if chapters is not None and ('dependency_plan' in t['output_types'] or t['details'].get('task',{}).get('review_scope')=='outline'):
                current=_blueprints(c,chapters)
                if {c.read(artifact_ref(a))['chapter_id'] for a in current}!=set(chapters):continue
                dynamic=[artifact_ref(a) for a in bibles+current]
                if t['details'].get('task',{}).get('review_scope')=='outline':
                    plans=artifacts(c,'dependency_plan')
                    if len(plans)!=1:continue
                    dynamic+=[artifact_ref(a) for a in plans]
            upstream=[c.state['artifacts'][c.state['latest'][r['artifact_id']]] for r in (dynamic if dynamic is not None else t['input_refs'])]
            if not all(a['validity_status']=='accepted' and a['impact_status'] in ('clean','reviewed_no_change') for a in upstream):continue
            with c.transaction('replan changed inputs'):
                if dynamic is not None:
                    c.state['tasks'][t['task_id']].setdefault('input_history',[]).append(t['input_refs']);c.state['tasks'][t['task_id']]['input_refs']=dynamic
                _reset_task(c,c.state['tasks'][t['task_id']])
                c.state['decisions'].append({'replanned_task':t['task_id'],'reason':'upstream versions changed; not a content-quality failure'})
    for t in c.state['tasks'].values():
        if t['status']=='running' and not t.get('dispatch_state') and slot_availability(c.state,t['role'],host_child_capacity)['allowed']: return copy.deepcopy(t)
    phase=c.state['phase']; proposals=[]
    def add(tid,role,kinds,refs=(),task=None,**details):
        proposals.append(dict(task_id=tid,role=role,output_types=kinds,input_refs=list(refs),details=dict(details,task=task or {})))
    refs=lambda kind:[artifact_ref(a) for a in artifacts(c,kind)]
    if phase=='persona_design':
        add('PERSONAS','interview',['persona_set'],task={'mode':'persona_design','persona_count':10},mode='persona_design')
    elif phase=='interview':
        persona_ref=refs('persona_set')[0]
        for persona in c.read(persona_ref)['personas']:
            pid=persona['persona_id']; chain=[]
            for stage,kind in [('Q','interview_questions'),('A','interview_answers'),('F','interview_questions'),('R','interview_record')]:
                tid=f'INT-{pid}-{stage}'
                prior=c.state['tasks'].get(chain[-1]) if chain else None
                if chain and (not prior or prior['status']!='accepted'): break
                previous=[ref for previous_id in chain for ref in c.state['tasks'][previous_id].get('output_refs',[])]
                add(tid,'interview',[kind],previous,task={'mode':stage,'persona':persona,'stage':{'Q':'Generate eight initial questions only.','A':'Answer the questions as this fictional persona only.','F':'Generate adaptive followup questions from this persona answers only.','R':'Answer followups and submit full interview_record including original eight domains, prior transcript, findings and limitations.'}[stage]},mode='interview',interview_chain=chain.copy(),provenance_refs=[persona_ref])
                chain.append(tid)
            last=c.state['tasks'].get(f'INT-{pid}-R')
            if last and last['status']=='accepted':
                add(f'QA-INT-{pid}','editor',['qa_report'],last['output_refs'],task={'persona':persona,'required_rules':['persona_consistency','simulation_labels','domain_coverage','independence'],'review':'Eight domains, persona consistency, own answer refs, hypothesis labels, and independence evidence.'},qa_variant='INTERVIEW')
    elif phase=='synthesis': add('SYNTHESIS','interview',['interview_synthesis'],refs('interview_record'),task={'mode':'synthesis'},mode='synthesis')
    elif phase=='architecture':
        bibles=refs('book_bible')
        if not bibles:
            add('BOOK-BIBLE','architect',['book_bible'],refs('interview_synthesis'),task={'design_stage':'bible','requirements':'Define the reader journey, voice and an ordered chapter outline (title, keywords, storyline per chapter). Choose the chapter count from the reader goal, not a fixed number.'})
        else:
            bible=c.read(bibles[0]);blueprints=[artifact_ref(a) for a in _blueprints(c,bible['chapters'])];existing={c.read(r)['chapter_id'] for r in blueprints}
            for entry in bible['outline']:
                cid=entry['chapter_id']
                if cid not in existing:add('BLUEPRINT-'+cid,'architect',['chapter_blueprint'],bibles+refs('interview_synthesis'),task={'chapter_id':cid,'design_stage':'blueprint','outline':entry,'requirements':'Design this chapter only: storyline (hook, beats, payoff) and ordered sections with keywords and storyline each.'},chapter_id=cid)
            if existing==set(bible['chapters']):
                plans=refs('dependency_plan')
                if not plans:add('DEPENDENCY-PLAN','architect',['dependency_plan'],bibles+blueprints,task={'design_stage':'dependencies','requirements':'Distinguish actual manuscript prerequisites (requires_actual) from weak context links using the blueprints.'})
                else:add('QA-OUTLINE','editor',['qa_report'],bibles+blueprints+plans,task={'review_scope':'outline','required_rules':sorted(OUTLINE_RULES),'review':'Review the whole reader journey: chapter storylines, section progression, keyword placement and fit for the reader. Fail with evidence when the outline does not carry the reader.'},qa_variant='OUTLINE')
    elif phase=='research':
        bible=c.read(refs('book_bible')[0])
        for cid in bible['chapters']:
            blueprint=[r for r in refs('chapter_blueprint') if c.read(r)['chapter_id']==cid]
            add('RESEARCH-'+cid,'research',['research_asset'],refs('book_bible')+blueprint,task={'chapter_id':cid,'research':'Resolve this chapter evidence needs only. If no external factual evidence is needed, submit an explicit disposition with supported_claims empty and limitations. Do not manufacture sources.'},chapter_id=cid)
    elif phase=='writing':
        handoffs=artifacts(c,'handoff_summary')
        for h in handoffs:
            q=[q for q in artifacts(c,'qa_report') if q['producer_role']=='editor' and artifact_ref(h) in c.read(artifact_ref(q))['target_refs']]
            source=c.check_ref(c.read(artifact_ref(h))['source_ref'])
            if not h.get('handoff_ready') and q and _qa(c,source,'fact-checker'):
                approve_handoff(c,artifact_ref(h),artifact_ref(q[-1]))
        graph=c.read(refs('dependency_plan')[0])['chapters']
        ready={c.read(artifact_ref(h))['chapter_id'] for h in artifacts(c,'handoff_summary') if h.get('handoff_ready')}
        active={t['details'].get('chapter_id') for t in c.state['tasks'].values() if t['role']=='writer' and (t['status']=='running' or (t['status']=='accepted' and all(c.state['artifacts'][ref_key(r)]['validity_status']=='accepted' for r in t.get('output_refs',[]))))}
        for cid in ready_chapters(graph,ready,active):
            contract=next(a for a in artifacts(c,'chapter_blueprint') if c.read(artifact_ref(a))['chapter_id']==cid)
            spec=next(x for x in graph if x['chapter_id']==cid); selected=[]; inputs=[artifact_ref(contract)]+[artifact_ref(a) for a in artifacts(c,'research_asset') if c.state['tasks'][a['task_id']]['details'].get('chapter_id') in (None,cid)]
            for h in artifacts(c,'handoff_summary'):
                predecessor=c.read(artifact_ref(h))['chapter_id']
                if predecessor in spec.get('requires_actual',[])+spec.get('context_links',[]) and h.get('handoff_ready'):
                    inputs.append(artifact_ref(h)); selected.append({'id':h['artifact_id'],'fields':['covered_topics','introduced_terms','open_loops'],'reason':f'{predecessor} to {cid}','relationship':'requires_actual' if predecessor in spec.get('requires_actual',[]) else 'context_link'})
            inputs+=refs('book_bible')+refs('dependency_plan')
            planned=[{'chapter_id':other['chapter_id'],'basis':'planned','scope':other.get('scope'),'reason':'weak relation; actual summary not ready'} for other in graph if other['chapter_id'] in spec.get('context_links',[]) and other['chapter_id'] not in ready]
            add(f'WRITE-{cid}','writer',['chapter_draft','handoff_summary','claim_register'],inputs,task={'chapter_id':cid,'blueprint':artifact_ref(contract)['artifact_id'],'instruction':'Write this chapter from its blueprint (read it via input_locations): hook, beats, payoff and the ordered sections as level-2 headings.'},chapter_id=cid,requires_actual=spec.get('requires_actual',[]),handoff_selections=selected,planned_context_links=planned)
        for draft in artifacts(c,'chapter_draft'):
            cid=c.read(artifact_ref(draft))['chapter_id']; task=c.state['tasks'][draft['task_id']]
            chapter_rules,chapter_scores=editorial_requirements(c.state['brief']['book_type'],'chapter')
            add(f'QA-editor-{cid}','editor',['qa_report'],task['output_refs']+refs('research_asset'),task={'required_rules':sorted(chapter_rules|{'summary_fidelity','unverified_preserved'}),'required_scores':sorted(chapter_scores),'review':'Read the whole draft as the Bible reader. Target draft and summary; report every required rule with block evidence. Fail reader_flow when sources, caveats or notices interrupt the narrative.'},chapter_id=cid)
            add(f'QA-fact-checker-{cid}','fact-checker',['qa_report'],task['output_refs']+refs('research_asset'),task={'required_rules':['claim_inventory','risk_sampling','source_alignment'],'review':'Inspect omitted claims and risk-based sources against the research assets.'},chapter_id=cid)
    elif phase=='integration': add('INTEGRATE','integrator',['integrated_manuscript'],refs('chapter_draft')+refs('handoff_summary'),task={'instruction':'Read summaries first, then chapters in bounded slices. Preserve chapter block IDs and order; submit change_request if semantic changes are needed.'})
    elif phase=='review':
        ref=refs('integrated_manuscript')[0]; blocks=c.read(ref)['blocks']
        for i in range(0,len(blocks),10):
            anchors=[b['id'] for b in blocks[i:i+10]]
            final_rules,final_scores=editorial_requirements(c.state['brief']['book_type'],'final')
            add(f'FINAL-EDITOR-{i}','editor',['qa_report'],[ref],task={'review':'Final raw-text editorial coverage of these blocks in the Bible voice','anchors':anchors,'required_rules':sorted(final_rules),'required_scores':sorted(final_scores)},source_slices=[{'ref':ref,'anchors':anchors}],qa_variant='FINAL',qa_index=i//10+1)
    elif phase=='publication': return {'operation':'publish','message':'Freeze accepted manuscript, render both formats, inspect every page, prepare final review.'}
    for p in proposals:
        if p['task_id'] not in c.state['tasks'] and slot_availability(c.state,p['role'],host_child_capacity)['allowed']:
            return c.issue(**p)
    requests=[{'task_id':t['task_id'],'refs':t['request_refs']} for t in c.state['tasks'].values() if t['status']=='blocked' and t.get('request_refs')]
    if requests:return {'operation':'resolve_requests','requests':requests,'message':'Route to source owner; never fabricate missing context.'}
    return {'operation':'advance_or_wait','phase':phase,'message':'Wait for running tasks, then advance through the deterministic phase gate.'}

def resolve_requests(c,task_id,additional_refs,reason):
    require(isinstance(reason,str) and len(reason.strip())>=10,'resolution rationale required')
    with c.transaction('resolve source request'):
        task=c.state['tasks'][task_id];require(task['status']=='blocked' and task.get('request_refs'),'no blocked request')
        for ref in additional_refs:c.check_ref(ref)
        requests=task.pop('request_refs')
        task['input_refs']+= [r for r in additional_refs if r not in task['input_refs']]
        _reset_task(c,task)
        task['details'].setdefault('resolved_requests',[]).append({'request_refs':requests,'additional_refs':additional_refs,'reason':reason})
        c.state['decisions'].append({'task_id':task_id,'resolved_requests':requests,'reason':reason})
    return task

def _reset_task(c,t):
    from .impact import affected_consumers
    outputs=t.get('output_refs',[])
    if outputs:
        from .naming import VARIABLE_KINDS
        t['expected_artifacts']=[{'artifact_id':r['artifact_id'],'artifact_type':c.state['artifacts'][ref_key(r)]['artifact_type']} for r in outputs if c.state['artifacts'][ref_key(r)]['artifact_type'] not in VARIABLE_KINDS]
    t.setdefault('attempt_history',[]).append({k:t.get(k) for k in ('attempt_id','submission_dir','agent_id','packet_hash','output_refs')})
    for ref in outputs:
        for key in [ref_key(ref)]+affected_consumers(ref,c.state['artifacts']):
            a=c.state['artifacts'][key];a['validity_status']='stale';a['handoff_ready']=False;a['impact_status']='affected'
    t['input_refs']=[artifact_ref(c.state['artifacts'][c.state['latest'][r['artifact_id']]]) for r in t['input_refs']]
    for request in t['details'].get('source_slices',[]):
        request['ref']=artifact_ref(c.state['artifacts'][c.state['latest'][request['ref']['artifact_id']]])
        source=c.read(request['ref'])
        if t['task_id'].startswith('FINAL-EDITOR-'):
            offset=int(t['task_id'].rsplit('-',1)[1]);request['anchors']=[b['id'] for b in source['blocks'][offset:offset+10]]
            t['details']['task']['anchors']=request['anchors']
        else:
            from .context import source_slice
            source_slice(source,request['anchors'])
    t['attempt_id']=uid('ATTEMPT');t['submission_dir']=t['submission_dir'].rsplit('/',1)[0]+'/'+t['attempt_id']
    safe_path(c.root,t['submission_dir']).mkdir(parents=True);t['status']='running';c.state['release']=None
    for key in ('dispatch_state','agent_id','packet_path','packet_hash','lease_id','host_status','output_refs'):t.pop(key,None)

def record_failure(c,task_id,failure):
    with c.transaction('failure routing'):
        require(c.state['status']=='running','run not running')
        t=c.state['tasks'][task_id]
        require(t.get('dispatch_state') not in ('intent','spawned'),'reconcile active host before retry')
        history=t.setdefault('failures',[]); decision=decide_retry(history,failure); history.append(dict(failure,at=now()))
        if decision['action'] in ('retry','revise'):
            from datetime import datetime,timezone,timedelta
            t['not_before']=(datetime.now(timezone.utc)+timedelta(seconds=decision['delay_seconds'])).isoformat()
            _reset_task(c,t)
        else:
            t['status']=decision['action']; c.state['status']=decision['action']
        c.state['decisions'].append({'task_id':task_id,'failure':failure,'decision':decision})
    return decision
