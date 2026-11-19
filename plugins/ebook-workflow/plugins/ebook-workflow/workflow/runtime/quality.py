import math
import random
from collections import defaultdict
from .validation import require, fields
from .contracts import artifact_ref

def sample_claims(claims,seed,expand=()):
    groups=defaultdict(list); selected=set(); population=[]; seen=set()
    for claim in claims:
        require(claim['id'] not in seen,'duplicate claim id'); seen.add(claim['id'])
        risk=claim['risk'] if claim['content_type'] in ('external_fact','procedure') else 'nonfactual'
        require(risk in ('high','medium','low','nonfactual'),'unknown risk')
        groups[(claim['chapter_id'],risk)].append(claim)
    rng=random.Random(seed)
    for (chapter,risk),group in sorted(groups.items()):
        group=sorted(group,key=lambda c:c['id'])
        critical=[c for c in group if c.get('critical_premise')]
        rest=[c for c in group if not c.get('critical_premise')]
        if risk=='high' or (chapter,risk) in expand: chosen=group
        else:
            ratio,minimum={'medium':(.2,5),'low':(.1,3),'nonfactual':(.05,3)}[risk]
            chosen=critical+rng.sample(rest,min(len(rest),max(minimum,math.ceil(len(rest)*ratio))))
        selected.update(c['id'] for c in chosen)
        population.append({'chapter':chapter,'risk':risk,'population_ids':[c['id'] for c in group],'selected_ids':[c['id'] for c in chosen]})
    return {'seed':seed,'selected_ids':sorted(selected),'strata':population,'expanded':list(expand)}

def evaluate_gates(reports,required_rules=(),required_scores=()):
    require(bool(reports),'no QA reports')
    for report in reports:
        require(report.get('verdict')=='pass','QA did not pass')
        require(bool(report.get('rules')),'no evidenced quality rules')
        require(set(required_rules)<={r.get('id') for r in report['rules']},'required QA rule missing')
        require(set(required_scores)<=report.get('scores',{}).keys(),'required rubric domain missing')
        for rule in report['rules']:
            fields(rule,('id','severity','passed','evidence'))
            require(type(rule['passed']) is bool and bool(rule['evidence']),'invalid rule evidence')
            require(rule['passed'] or rule['severity']=='minor','mandatory rule failure')
        for score in report.get('scores',{}).values():
            require(type(score) in (int,float) and 3<=score<=4,'core rubric below threshold')
    return True

CHAPTER_READING_RULES={'voice_match','storyline_followed','examples_before_rules','reader_flow','hook_payoff'}
FINAL_READING_RULES={'voice_match','reader_flow'}

def editorial_requirements(book_type,scope='chapter'):
    """Required editor rule ids and rubric scores; scope is 'chapter' (whole draft) or 'final' (10-block slices)."""
    rule={'practical':'procedure_feasibility','essay':'author_perspective','fiction':'story_continuity','mixed':'mixed_content'}[book_type]
    reading={'chapter':CHAPTER_READING_RULES,'final':FINAL_READING_RULES}[scope]
    return {'content_integrity','type_consistency','author_attribution','rights_safety',rule}|reading, {'clarity','coherence','requirements'}

def lint_prose(blocks):
    """Deterministic part of reader flow: sources live in citations/links, never inside body text."""
    import re
    for block in blocks:
        if block.get('heading_level'):continue
        text=block['text']
        require(not re.search(r'https?://',text,re.I),f"{block['id']}: URLs belong in links, not in body text")
        for citation in block.get('citations',[]):
            require(citation.strip() not in text,f"{block['id']}: source titles belong in citations, not in body text")
    return True

def validate_fact_report(draft,claims,report,asset_payloads,cached=None):
    evaluate_gates([report],{'claim_inventory','risk_sampling','source_alignment'})
    inventory=claims+report.get('discovered_claims',[])
    blocks={b['id']:b for b in draft['blocks']}
    covered={c.get('block_id') for c in inventory}
    for block_id,block in blocks.items():
        if block_id not in covered:
            require(block['content_type'] not in ('external_fact','procedure'),'factual block missing claim inventory')
            inventory.append({'id':'AUDIT-'+block_id,'chapter_id':draft['chapter_id'],'block_id':block_id,'risk':'low','content_type':block['content_type']})
    for claim in inventory:
        require(claim.get('block_id') in blocks,'claim anchor missing')
    seed=report.get('sampling_seed'); require(type(seed) is int,'sampling seed missing')
    expand=[tuple(x) for x in report.get('expanded_strata',[])]
    plan=sample_claims(inventory,seed,expand)
    require(set(report.get('selected_claim_ids',[]))==set(plan['selected_ids']),'risk sampling coverage mismatch')
    verdicts={v['claim_id']:v for v in report.get('claim_verdicts',[])}
    indexed={claim['id']:claim for claim in inventory}
    require(set(plan['selected_ids'])<=verdicts.keys(),'missing sampled claim verdict')
    for cid in plan['selected_ids']:
        claim=indexed[cid]; verdict=verdicts[cid]
        require(verdict.get('reason'),'claim verdict rationale missing')
        if claim['content_type'] not in ('external_fact','procedure'):
            require(verdict.get('status')=='not_applicable','nonfactual claim should receive type QA')
        else:
            require(verdict.get('status')=='verified','selected factual claim unresolved')
            evidence_claim_id=cid
            if verdict.get('reused_from'):
                prior=(cached or {}).get(cid)
                require(prior and verdict['reused_from']==prior['qa_ref'] and verdict.get('evidence')==prior['verdict'].get('evidence'),'verification reuse lacks exact matching conditions/source/QA')
                evidence_claim_id=prior['claim_id']
            evidence=verdict.get('evidence',[]); require(evidence,'claim evidence missing')
            for item in evidence:
                asset=asset_payloads.get(item.get('asset_id'))
                require(asset and asset['access_status']=='available','original evidence unavailable')
                from .research import validate_research_asset
                validate_research_asset(asset)
                require(any(l.get('claim_id')==evidence_claim_id and l.get('location')==item.get('location') for l in asset['evidence_locators']),'claim source locator mismatch')
        if verdict.get('major_error_found'):
            risk=claim['risk'] if claim['content_type'] in ('external_fact','procedure') else 'nonfactual'
            require((claim['chapter_id'],risk) in expand,'major error requires full stratum audit')
    return plan

def review_coverage(ref,block_ids,reports):
    reviewed=set()
    for report in reports:
        if report.get('verdict')=='pass' and ref in report.get('target_refs',[]):
            reviewed.update(report.get('coverage',[]))
    required=set(block_ids)
    return {'complete':bool(required) and required<=reviewed,'missing':sorted(required-reviewed),
            'ratio':len(required&reviewed)/len(required) if required else 0}

def approve_handoff(c,handoff_ref,qa_ref):
    with c.transaction('handoff quality gate'):
        handoff=c.check_ref(handoff_ref); qa=c.check_ref(qa_ref)
        require(qa['producer_role']=='editor' and qa['task_id']!=handoff['task_id'],'independent editor required')
        report=c.read(qa_ref); summary=c.read(handoff_ref)
        c.check_ref(summary['source_ref'])
        require(handoff_ref in report['target_refs'] and summary['source_ref'] in report['target_refs'],'QA must cover summary and source version')
        require({'summary_fidelity','unverified_preserved'}<={r['id'] for r in report['rules']},'handoff rules missing')
        evaluate_gates([report])
        from .flow import artifacts,_qa
        draft=c.check_ref(summary['source_ref'])
        fact_reports=_qa(c,draft,'fact-checker');require(fact_reports,'prerequisite fact checks missing')
        registers=[c.read(r)['claims'] for r in c.state['tasks'][draft['task_id']]['output_refs'] if c.check_ref(r)['artifact_type']=='claim_register']
        require(registers,'claim register missing')
        assets={c.read(artifact_ref(a))['asset_id']:c.read(artifact_ref(a)) for a in artifacts(c,'research_asset')}
        from .claim_cache import reusable_verdicts
        source_refs=[artifact_ref(a) for a in artifacts(c,'research_asset')]
        for fact_report in fact_reports: validate_fact_report(c.read(summary['source_ref']),registers[0],fact_report,assets,reusable_verdicts(c,registers[0],source_refs))
        handoff['handoff_ready']=True; handoff['qa_report_refs']=[qa_ref]

OUTLINE_RULES={'storyline_arc','section_progression','keyword_coverage','reader_fit'}

def check_design_payload(kind,payload):
    """Cross-field outline checks the schema cannot express."""
    if kind=='book_bible':
        require([o['chapter_id'] for o in payload['outline']]==payload['chapters'],'Bible outline must list the chapters in order')
    if kind=='chapter_blueprint':
        ids=[s['section_id'] for s in payload['sections']]
        require(ids==[f"{payload['chapter_id']}-S{i:02d}" for i in range(1,len(ids)+1)],'section ids must run CHnn-S01, S02, ... in order')
    return payload

def check_draft_structure(blocks,sections):
    """Level-2 headings of a draft are the blueprint sections, in order."""
    if not sections:return True
    headings=[b['text'].strip() for b in blocks if b.get('heading_level')==2]
    require(headings==[s['title'].strip() for s in sections],'draft section headings must match the blueprint sections in order')
    return True
