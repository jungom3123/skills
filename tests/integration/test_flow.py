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
            refs=c.accept(dict(submission_id='REQUEST-1',book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id='WRITE',attempt_id=t['attempt_id'],files=[dict(artifact_id='CONTEXT-1',artifact_type='context_request',relative_path='request.json',content_hash=digest(raw),media_type='application/json')]))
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
