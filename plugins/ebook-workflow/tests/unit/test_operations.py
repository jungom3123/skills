import tempfile
import unittest
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.dispatch import prepare_dispatch,reconcile_dispatch,record_usage
from workflow.runtime.validation import ValidationError

class OperationTests(unittest.TestCase):
    def test_unspawned_intent_requires_host_absence_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());c.issue('TASK','writer',['chapter_draft']);prepare_dispatch(c,'TASK',1)
            with self.assertRaises(ValidationError): reconcile_dispatch(c,'TASK','')
            reconcile_dispatch(c,'TASK','Observed host list contains no corresponding agent; spawn failed before creation')
            self.assertNotIn('dispatch_state',c.state['tasks']['TASK'])
    def test_search_budget_rejects_overrun_before_reservation(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            record_usage(c,96,'reserve_search')
            with self.assertRaises(ValidationError): record_usage(c,1,'reserve_search')
            self.assertEqual(c.state['usage']['searches'],96)
