"""Deterministic fake-host integration, NEVER evidence of actual model quality."""
import tempfile
import unittest
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.flow import next_work,advance_phase,artifacts
from workflow.runtime.dispatch import prepare_dispatch,record_spawn,record_terminal
from workflow.runtime.contracts import canonical,digest,artifact_ref
from workflow.runtime.interview import TOPICS
from workflow.runtime.quality import editorial_requirements

def fixture_payloads(c,t):
    details=t['details']['task'];result=[]
    for kind in t['output_types']:
        payload={'schema_version':'1.0'}
        if kind=='persona_set': payload['personas']=[{'persona_id':f'PERSONA-{i:02d}','persona_version':'1.0','constraints':'fictional'} for i in range(1,11)]
        elif kind in ('interview_questions','interview_answers','interview_record'):
            pid=details['persona']['persona_id'];payload.update(persona_id=pid,mode=details['mode'])
            if kind=='interview_questions':payload['questions']=[{'topic':x,'question':'Fictional question'} for x in sorted(TOPICS)]
            elif kind=='interview_answers':payload['transcript']=[{'turn_id':'T1','topic':'situation','question':'Q','answer':'A'}]
            else:
                payload.update(persona_version='1.0',skill_version='1.0',data_type='simulated_interview',
                               transcript=[{'turn_id':f'T{i}','topic':x,'question':'Q','answer':'Fictional A'} for i,x in enumerate(sorted(TOPICS))],
                               findings=[{'finding_id':'F1','problem':'hypothesis','evidence_type':'simulated_statement','validation_status':'hypothesis','evidence_turn_ids':['T0']}],open_questions=[])
        elif kind=='interview_synthesis':payload.update(interview_refs=t['input_refs'],hypotheses=['fictional'],counterexamples=['fictional'])
        elif kind=='book_bible':payload.update(book_type=c.state['brief']['book_type'],core={'style':'brief'},chapters=['CH01','CH02'])
        elif kind=='dependency_plan':payload['chapters']=[{'chapter_id':'CH01','requires_actual':[],'context_links':[]},{'chapter_id':'CH02','requires_actual':['CH01'],'context_links':[]}]
        elif kind=='chapter_blueprint':
            for cid in ('CH01','CH02'):
                result.append((f'CHAPTER-BLUEPRINT-{cid}',kind,dict(payload,chapter_id=cid,purpose='fixture',scope='own chapter',exclusions=[],output_requirements=['draft'])))
            continue
        elif kind=='research_asset':
            payload.update(asset_id='SOURCE',title='fictional disposition',source_type='user_input',source_url_or_path='fixture',author_or_publisher=None,published_at=None,updated_at=None,retrieved_at='2026-10-14T00:00:00+09:00',access_status='unavailable',evidence_locators=[],supported_claims=[],limitations=['No factual evidence claimed'],usage_rights='test fixture',conflicting_sources=[],snapshot_ref=None,content_hash=None)
        elif kind=='chapter_draft':payload.update(chapter_id=details['chapter_id'],blocks=[{'id':details['chapter_id']+'-B1','text':'명시적으로 가상의 예시입니다.','content_type':'hypothetical_example'}])
        elif kind=='handoff_summary':
            aid,_,draft=next(x for x in result if x[1]=='chapter_draft')
            payload.update(chapter_id=details['chapter_id'],source_ref={'artifact_id':aid,'version':1,'content_hash':digest(canonical(draft))},basis='observed',summary_scope='own_chapter_only',covered_topics=[],introduced_terms=[],constraints_and_caveats=[],open_loops=[],unverified_items=[],read_more_refs=[])
        elif kind=='claim_register':payload['claims']=[]
        elif kind=='qa_report':
            rules=set(details.get('required_rules',[]));scores={}
            if not rules:
                rules,scoreset=editorial_requirements(c.state['brief']['book_type']);rules|={'summary_fidelity','unverified_preserved'};scores={s:3 for s in scoreset}
            coverage=[]
            for ref in t['input_refs']:
                data=c.read(ref);coverage.extend(b['id'] for b in data.get('blocks',[]))
            if t['role']=='fact-checker':
                rules={'claim_inventory','risk_sampling','source_alignment'}
                ids=['AUDIT-'+x for x in coverage]
                payload.update(sampling_seed=7,selected_claim_ids=ids,claim_verdicts=[{'claim_id':i,'status':'not_applicable','reason':'fictional fixture'} for i in ids])
            payload.update(target_refs=t['input_refs'],verdict='pass',rules=[{'id':r,'severity':'critical','passed':True,'evidence':'SIMULATED QA FIXTURE ONLY'} for r in sorted(rules)],coverage=coverage,reviewer_task=t['task_id'],scores=scores)
        elif kind=='integrated_manuscript':
            drafts=sorted(artifacts(c,'chapter_draft'),key=lambda a:c.read(artifact_ref(a))['chapter_id'])
            payload.update(chapter_refs=[artifact_ref(a) for a in drafts],blocks=[b for a in drafts for b in c.read(artifact_ref(a))['blocks']])
        if kind=='research_asset':aid=t['output_patterns'][kind]+'001'
        else:aid=next(a['artifact_id'] for a in t['expected_artifacts'] if a['artifact_type']==kind)
        result.append((aid,kind,payload))
    return result

class SimulatedFlowTests(unittest.TestCase):
    def test_explicit_pipeline_reaches_publication_but_never_human_completion(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());dispatched=0
            for _ in range(150):
                work=next_work(c)
                if work.get('operation')=='publish':break
                if work.get('operation')=='advance_or_wait':advance_phase(c);continue
                prepare_dispatch(c,work['task_id'],3);dispatched+=1
                record_spawn(c,work['task_id'],f'SIMULATED-HOST-{dispatched}')
                record_terminal(c,f'SIMULATED-HOST-{dispatched}','completed','SIMULATION ONLY, no real Agent')
                t=c.state['tasks'][work['task_id']];files=[]
                for aid,kind,payload in fixture_payloads(c,t):
                    name=aid+'.json';raw=canonical(payload);(c.root/t['submission_dir']/name).write_bytes(raw)
                    files.append(dict(artifact_id=aid,artifact_type=kind,relative_path=name,content_hash=digest(raw),media_type='application/json'))
                c.accept(dict(submission_id='S-'+t['attempt_id'],book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=t['task_id'],attempt_id=t['attempt_id'],files=files))
            self.assertEqual(c.state['phase'],'publication')
            self.assertEqual(len(artifacts(c,'interview_record')),10)
            self.assertEqual(c.state['status'],'running')
            self.assertIsNone(c.state['release'])
