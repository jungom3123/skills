import tempfile
import unittest
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.dispatch import prepare_dispatch, record_spawn, record_terminal
from workflow.runtime.validation import ValidationError

class DispatchTests(unittest.TestCase):
    def test_capacity_and_terminal_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            for i in range(3):
                t=c.issue(f'TASK{i}','writer',['chapter_draft'])
                e=prepare_dispatch(c,t['task_id'],3)
                self.assertEqual(e['spawn']['fork_turns'],'none')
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
