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
