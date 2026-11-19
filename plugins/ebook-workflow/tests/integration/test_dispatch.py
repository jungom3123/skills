import tempfile
import unittest
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.dispatch import prepare_dispatch, record_spawn, record_terminal
from workflow.runtime.validation import ValidationError

class DispatchTests(unittest.TestCase):
    def test_saturated_writer_quota_does_not_block_ready_editor(self):
        from workflow.runtime.flow import next_work
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            for i in range(4):
                c.issue(f'WRITE-{i}','writer',['chapter_draft']);prepare_dispatch(c,f'WRITE-{i}',8)
            c.issue('WAITING-WRITER','writer',['chapter_draft'])
            c.issue('READY-EDITOR','editor',['qa_report'])
            self.assertEqual(next_work(c)['task_id'],'READY-EDITOR')

    def test_eight_total_slots_with_only_four_writers(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            for i in range(4):
                c.issue(f'WRITE-{i}','writer',['chapter_draft'])
                prepare_dispatch(c,f'WRITE-{i}',8)
                record_spawn(c,f'WRITE-{i}',f'writer-{i}')
            c.issue('WRITE-5','writer',['chapter_draft'])
            before=c.state['usage']['attempts']
            with self.assertRaisesRegex(ValidationError,'writer'):prepare_dispatch(c,'WRITE-5',8)
            self.assertEqual(c.state['usage']['attempts'],before)
            for i in range(4):
                c.issue(f'EDIT-{i}','editor',['qa_report']);prepare_dispatch(c,f'EDIT-{i}',8)
            c.issue('NINTH','research',['research_asset'])
            with self.assertRaisesRegex(ValidationError,'slot'):prepare_dispatch(c,'NINTH',8)
            c.cancel('WRITE-0')
            with self.assertRaisesRegex(ValidationError,'slot|writer'):prepare_dispatch(c,'WRITE-5',8)
            record_terminal(c,'writer-0','cancelled','host confirms writer terminal')
            self.assertIn('packet',prepare_dispatch(c,'WRITE-5',8))

    def test_larger_host_does_not_expand_eight_slot_policy(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            for i in range(8):
                c.issue(f'EDIT-{i}','editor',['qa_report']);prepare_dispatch(c,f'EDIT-{i}',16)
            c.issue('NINTH','editor',['qa_report'])
            with self.assertRaisesRegex(ValidationError,'slot'):prepare_dispatch(c,'NINTH',16)

    def test_unbound_intent_reserves_writer_slot_and_retries_are_idempotent(self):
        from workflow.runtime.dispatch import reconcile_dispatch
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            for i in range(4):
                c.issue(f'WRITE-{i}','writer',['chapter_draft']);prepare_dispatch(c,f'WRITE-{i}',8)
            original=c.state['usage']['attempts'];lease=prepare_dispatch(c,'WRITE-0',8)
            self.assertEqual(c.state['usage']['attempts'],original)
            self.assertEqual(lease['lease_id'],prepare_dispatch(c,'WRITE-0',8)['lease_id'])
            c.issue('FIFTH','writer',['chapter_draft'])
            with self.assertRaisesRegex(ValidationError,'writer'):prepare_dispatch(c,'FIFTH',8)
            reconcile_dispatch(c,'WRITE-0','host confirms no child was ever created')
            self.assertIn('packet',prepare_dispatch(c,'FIFTH',8))

    def test_missing_host_capacity_is_not_assumed(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());c.issue('WRITE','writer',['chapter_draft'])
            with self.assertRaises(ValidationError):prepare_dispatch(c,'WRITE')

    def test_existing_policy_snapshot_can_remain_stricter(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            with c.transaction('fixture: pinned old concurrency'):
                c.state['policy_snapshot']['concurrency']['max_active_subagents']=2
            for i in range(2):
                c.issue(f'EDIT-{i}','editor',['qa_report']);prepare_dispatch(c,f'EDIT-{i}',8)
            c.issue('THIRD','editor',['qa_report'])
            with self.assertRaisesRegex(ValidationError,'slot'):prepare_dispatch(c,'THIRD',8)

    def test_capacity_and_terminal_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            for i in range(3):
                t=c.issue(f'TASK{i}','writer',['chapter_draft'])
                e=prepare_dispatch(c,t['task_id'],3)
                self.assertEqual(e['spawn'],{'subagent_type':'ebook-workflow:writer','context':'fresh','background':True})
                self.assertEqual(e['host_call_required'],'Agent')
                self.assertIn('instruction_hash',e['packet'])
                record_spawn(c,t['task_id'],f'agent-{i}')
            extra=c.issue('EXTRA','writer',['chapter_draft'])
            with self.assertRaises(ValidationError): prepare_dispatch(c,'EXTRA',3)
            c.cancel('TASK0')
            with self.assertRaises(ValidationError): prepare_dispatch(c,'EXTRA',3)
            record_terminal(c,'agent-0','cancelled','host list confirms terminal')
            self.assertIn('packet',prepare_dispatch(c,'EXTRA',3))
    def test_unknown_agent_and_missing_role_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            with self.assertRaises(ValidationError): record_terminal(c,'unknown','completed','host evidence')
