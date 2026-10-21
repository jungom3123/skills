import tempfile
import unittest
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.flow import next_work, advance_phase, record_failure
from workflow.runtime.validation import ValidationError
from workflow.runtime.contracts import canonical,digest

class FlowTests(unittest.TestCase):
    def test_writer_can_request_missing_context_without_fabricating_draft(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE','writer',['chapter_draft'])
            payload=dict(schema_version='1.0',requester_task='WRITE',missing_information='source wording',why_needed='avoid inventing a quotation',requested_refs_or_topics=['exact quote'],blocking=True,max_scope='one paragraph',known_versions=[])
            raw=canonical(payload);(c.root/t['submission_dir']/'request.json').write_bytes(raw)
            refs=c.accept(dict(submission_id='REQUEST-1',book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id='WRITE',attempt_id=t['attempt_id'],files=[dict(artifact_id='CONTEXT-REQUEST-WRITE-001',artifact_type='context_request',relative_path='request.json',content_hash=digest(raw),media_type='application/json')]))
            self.assertEqual(c.state['tasks']['WRITE']['status'],'blocked')
            self.assertEqual(c.state['tasks']['WRITE']['request_refs'],refs)
            self.assertNotIn('output_refs',c.state['tasks']['WRITE'])
    def test_initial_work_is_persona_design_and_phase_cannot_skip(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            work=next_work(c)
            self.assertEqual(work['role'],'interview')
            self.assertEqual(work['details']['mode'],'persona_design')
            self.assertEqual(work['output_types'],['persona_set'])
            with self.assertRaises(ValidationError): advance_phase(c)
    def test_quality_retries_get_new_attempt_then_block(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief()); t=c.issue('WRITE','writer',['chapter_draft'])
            failure={'rule_id':'Q1','target_id':'CH1','root_cause_category':'missing'}
            result=record_failure(c,'WRITE',failure)
            self.assertEqual(result['action'],'revise')
            self.assertNotEqual(c.state['tasks']['WRITE']['attempt_id'],t['attempt_id'])
            record_failure(c,'WRITE',failure)
            result=record_failure(c,'WRITE',failure)
            self.assertEqual(result['action'],'blocked')
            self.assertEqual(c.state['status'],'blocked')

class NamingFlowTests(unittest.TestCase):
    def _manifest(self,c,t,files):
        return dict(submission_id='SUB-'+t['attempt_id'],book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=t['task_id'],attempt_id=t['attempt_id'],files=files)
    def _file(self,c,t,artifact_id,kind,payload):
        raw=canonical(payload);name=artifact_id+'.json';(c.root/t['submission_dir']/name).write_bytes(raw)
        return dict(artifact_id=artifact_id,artifact_type=kind,relative_path=name,content_hash=digest(raw),media_type='application/json')
    def test_manifest_must_use_assigned_artifact_ids(self):
        from workflow.runtime.context import build_packet
        draft={'schema_version':'1.0','chapter_id':'CH01','blocks':[{'id':'CH01-B01','text':'가상 예시입니다.','content_type':'hypothetical_example'}]}
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01'})
            self.assertEqual(t['expected_artifacts'],[{'artifact_id':'CHAPTER-DRAFT-CH01','artifact_type':'chapter_draft'}])
            packet=build_packet(c,t,'rules')
            self.assertEqual(packet['output_targets'][0]['artifact_id'],'CHAPTER-DRAFT-CH01')
            self.assertEqual(packet['output_targets'][0]['next_version'],1)
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'DRAFT-1','chapter_draft',draft)]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'CHAPTER-DRAFT-CH01','chapter_draft',draft)]))
            self.assertEqual(refs[0]['artifact_id'],'CHAPTER-DRAFT-CH01')
            self.assertIn('/artifacts/CHAPTER-DRAFT-CH01/v1/',c.state['artifacts']['CHAPTER-DRAFT-CH01@1']['relative_path'])
    def test_request_ids_follow_task_pattern(self):
        payload=dict(schema_version='1.0',requester_task='WRITE-CH01',missing_information='x',why_needed='y',requested_refs_or_topics=['z'],blocking=True,max_scope='one paragraph',known_versions=[])
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01'})
            packet=__import__('workflow.runtime.context',fromlist=['build_packet']).build_packet(c,t,'rules')
            self.assertEqual(packet['output_patterns'],{'context_request':'CONTEXT-REQUEST-WRITE-CH01-','change_request':'CHANGE-REQUEST-WRITE-CH01-'})
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'CONTEXT-1','context_request',payload)]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'CONTEXT-REQUEST-WRITE-CH01-001','context_request',payload)]))
            self.assertEqual(c.state['tasks']['WRITE-CH01']['request_refs'],refs)
    def test_research_assets_are_sequential_and_revisions_can_add(self):
        asset=lambda n:dict(schema_version='1.0',asset_id=n,title='fictional',source_type='user_input',source_url_or_path='fixture',author_or_publisher=None,published_at=None,updated_at=None,retrieved_at='2026-10-21T00:00:00+09:00',access_status='unavailable',evidence_locators=[],supported_claims=[],limitations=['none'],usage_rights='test',conflicting_sources=[],snapshot_ref=None,content_hash=None)
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('RESEARCH-CH02','research',['research_asset'],details={'chapter_id':'CH02'})
            self.assertEqual(t['expected_artifacts'],[])
            self.assertEqual(c.state['tasks']['RESEARCH-CH02']['output_patterns'],{'research_asset':'RESEARCH-ASSET-CH02-','context_request':'CONTEXT-REQUEST-RESEARCH-CH02-','change_request':'CHANGE-REQUEST-RESEARCH-CH02-'})
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'SOURCES-CH02','research_asset',asset('a'))]))
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-002','research_asset',asset('a'))]))
            c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-001','research_asset',asset('a')),self._file(c,t,'RESEARCH-ASSET-CH02-002','research_asset',asset('b'))]))
            record_failure(c,'RESEARCH-CH02',{'rule_id':'R','target_id':'RESEARCH-ASSET-CH02-001','root_cause_category':'missing'})
            t=c.state['tasks']['RESEARCH-CH02']
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-001','research_asset',asset('a2'))]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-00'+str(i),'research_asset',asset('v'+str(i))) for i in (1,2,3)]))
            self.assertEqual([r['version'] for r in refs],[2,2,1])

class ArchitectureFlowTests(unittest.TestCase):
    def _submit(self,c,t,payloads):
        files=[]
        for kind,payload in payloads:
            aid=next(a['artifact_id'] for a in t['expected_artifacts'] if a['artifact_type']==kind) if kind!='research_asset' else t['output_patterns'][kind]+'001'
            raw=canonical(payload);name=aid+'.json';(c.root/t['submission_dir']/name).write_bytes(raw)
            files.append(dict(artifact_id=aid,artifact_type=kind,relative_path=name,content_hash=digest(raw),media_type='application/json'))
        return c.accept(dict(submission_id='SUB-'+t['attempt_id'],book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=t['task_id'],attempt_id=t['attempt_id'],files=files))
    def test_outline_is_designed_in_four_steps_and_gated_by_outline_qa(self):
        from tests.support import bible_payload, blueprint_payload
        from workflow.runtime.quality import OUTLINE_RULES
        from workflow.runtime.dispatch import prepare_dispatch,record_spawn,record_terminal
        def take(c):
            work=next_work(c);prepare_dispatch(c,work['task_id'],8)
            record_spawn(c,work['task_id'],'SIM-'+work['task_id']);record_terminal(c,'SIM-'+work['task_id'],'completed','simulation only')
            return work
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            with c.transaction('fixture'): c.state['phase']='architecture'
            t=take(c);self.assertEqual((t['task_id'],t['role'],t['output_types']),('BOOK-BIBLE','architect',['book_bible']))
            self.assertEqual(next_work(c)['operation'],'advance_or_wait')
            self._submit(c,t,[('book_bible',bible_payload())])
            first=take(c);second=take(c)
            self.assertEqual({first['task_id'],second['task_id']},{'BLUEPRINT-CH01','BLUEPRINT-CH02'})
            self.assertEqual(first['details']['chapter_id'],'CH01');self.assertEqual(first['details']['task']['outline']['chapter_id'],'CH01')
            self.assertEqual(next_work(c)['operation'],'advance_or_wait')
            for t in (first,second): self._submit(c,t,[('chapter_blueprint',blueprint_payload(t['details']['chapter_id']))])
            t=take(c);self.assertEqual(t['task_id'],'DEPENDENCY-PLAN')
            self.assertEqual(len([r for r in t['input_refs'] if r['artifact_id'].startswith('CHAPTER-BLUEPRINT')]),2)
            self._submit(c,t,[('dependency_plan',dict(schema_version='1.0',chapters=[dict(chapter_id='CH01',requires_actual=[],context_links=[]),dict(chapter_id='CH02',requires_actual=['CH01'],context_links=[])]))])
            t=take(c);self.assertEqual((t['task_id'],t['role']),('QA-OUTLINE','editor'))
            self.assertEqual(t['expected_artifacts'][0]['artifact_id'],'QA-REPORT-BOOK-OUTLINE')
            self.assertEqual(set(t['details']['task']['required_rules']),OUTLINE_RULES)
            with self.assertRaises(ValidationError): advance_phase(c)
            report=dict(schema_version='1.0',target_refs=t['input_refs'],verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='fixture') for r in sorted(OUTLINE_RULES)],coverage=[],reviewer_task='QA-OUTLINE')
            self._submit(c,t,[('qa_report',report)])
            self.assertEqual(advance_phase(c),'research')
            tasks={take(c)['task_id'],take(c)['task_id']}
            self.assertEqual(tasks,{'RESEARCH-CH01','RESEARCH-CH02'})
            with self.assertRaises(ValidationError): advance_phase(c)
            asset=lambda cid:dict(schema_version='1.0',asset_id='A-'+cid,title='disposition',source_type='user_input',source_url_or_path='fixture',author_or_publisher=None,published_at=None,updated_at=None,retrieved_at='2026-10-21T00:00:00+09:00',access_status='unavailable',evidence_locators=[],supported_claims=[],limitations=['none'],usage_rights='test',conflicting_sources=[],snapshot_ref=None,content_hash=None)
            for tid in ('RESEARCH-CH01','RESEARCH-CH02'): self._submit(c,c.state['tasks'][tid],[('research_asset',asset(tid[-4:]))])
            self.assertEqual(sorted(c.state['latest']),sorted(['BOOK-BIBLE','CHAPTER-BLUEPRINT-CH01','CHAPTER-BLUEPRINT-CH02','DEPENDENCY-PLAN','QA-REPORT-BOOK-OUTLINE','RESEARCH-ASSET-CH01-001','RESEARCH-ASSET-CH02-001']))
            self.assertEqual(advance_phase(c),'writing')
            write=take(c);self.assertEqual(write['task_id'],'WRITE-CH01')
            self.assertEqual([r['artifact_id'] for r in write['input_refs'] if r['artifact_id'].startswith('RESEARCH')],['RESEARCH-ASSET-CH01-001'])
            self.assertEqual([s['section_id'] for s in write['details']['task']['sections']],['CH01-S01','CH01-S02'])
            draft=dict(schema_version='1.0',chapter_id='CH01',blocks=[{'id':'CH01-H1','text':'절 하나','content_type':'author_view','heading_level':2},{'id':'CH01-H2','text':'절 둘','content_type':'author_view','heading_level':2},{'id':'CH01-B1','text':'가상 예시.','content_type':'hypothetical_example'}])
            summary=dict(schema_version='1.0',chapter_id='CH01',source_ref=dict(artifact_id='CHAPTER-DRAFT-CH01',version=1,content_hash=digest(canonical(draft))),basis='observed',summary_scope='own_chapter_only',covered_topics=[],introduced_terms=[],constraints_and_caveats=[],open_loops=[],unverified_items=[],read_more_refs=[])
            self._submit(c,write,[('chapter_draft',draft),('handoff_summary',summary),('claim_register',dict(schema_version='1.0',claims=[]))])
            from workflow.runtime.quality import editorial_requirements
            reviews={take(c)['task_id']:None for _ in range(2)}
            self.assertEqual(set(reviews),{'QA-editor-CH01','QA-fact-checker-CH01'})
            editor=c.state['tasks']['QA-editor-CH01']
            self.assertEqual(editor['expected_artifacts'][0]['artifact_id'],'QA-REPORT-CH01-EDITOR')
            self.assertTrue(editorial_requirements('practical','chapter')[0]|{'summary_fidelity','unverified_preserved'}<=set(editor['details']['task']['required_rules']))
    def test_draft_must_follow_blueprint_sections(self):
        from tests.support import blueprint_payload
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01','task':blueprint_payload('CH01')})
            body={'id':'CH01-B01','text':'본문','content_type':'author_view'}
            with self.assertRaises(ValidationError): self._submit(c,t,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=[body]))])
            heading=lambda n,s:{'id':f'CH01-H{n}','text':s,'content_type':'author_view','heading_level':2}
            self._submit(c,t,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=[heading(1,'절 하나'),body,heading(2,'절 둘')]))])
