import unittest
from tests.support import ROOT
from workflow.runtime.scheduler import ready_chapters, validate_graph
from workflow.runtime.budget import admit
from workflow.runtime.retry import decide_retry
from workflow.runtime.context import select_handoffs, check_budget, source_slice
from workflow.runtime.impact import affected_consumers
from workflow.runtime.validation import ValidationError

class RoutingTests(unittest.TestCase):
    def test_actual_dependency_waits_and_branching_is_parallel(self):
        graph=[{'chapter_id':'CH1','requires_actual':[]}, {'chapter_id':'CH2','requires_actual':['CH1']},
               {'chapter_id':'CH3','requires_actual':['CH1']}, {'chapter_id':'CH4','requires_actual':['CH1']}, {'chapter_id':'CH5','requires_actual':['CH2','CH3','CH4']}]
        self.assertEqual(ready_chapters(graph,set()),['CH1'])
        self.assertEqual(ready_chapters(graph,{'CH1'}),['CH2','CH3','CH4'])
        self.assertNotIn('CH5',ready_chapters(graph,{'CH1','CH2'}))
        graph[0]['requires_actual']=['CH5']
        with self.assertRaises(ValidationError): validate_graph(graph)
        sequential=[{'chapter_id':'CH1','requires_actual':[]},{'chapter_id':'CH2','requires_actual':['CH1']},{'chapter_id':'CH3','requires_actual':['CH2']},{'chapter_id':'CH4','requires_actual':['CH1','CH2','CH3']},{'chapter_id':'CH5','requires_actual':['CH4']}]
        self.assertEqual(ready_chapters(sequential,{'CH1','CH2','CH3'}),['CH4'])
        self.assertEqual(ready_chapters(sequential,{'CH1','CH2','CH3','CH4'}),['CH5'])
    def test_search_budget_reserves_qa_and_inflight_work(self):
        self.assertFalse(admit({'searches':95},{'searches':1},{'searches':1})['allowed'])
        self.assertTrue(admit({'searches':95},{},{'searches':1})['allowed'])
        self.assertTrue(admit({'searches':96},{},{'searches':1},essential=True)['warning'])
        self.assertFalse(admit({'searches':119},{'searches':1},{'searches':1},essential=True)['allowed'])
        self.assertIsNone(admit({}, {}, {})['monetary_cost'])
    def test_attempts_and_run_time_are_recorded_but_not_limited(self):
        old_run={'max_root_dispatched_task_attempts':200,'max_research_search_requests':120,'max_automatic_run_seconds':14400,'qa_and_publishing_reserve_fraction':0.2,'warning_fraction':0.8}
        for policy in (None,old_run):
            result=admit({'attempts':900,'seconds':90000},{},{'attempts':1},policy=policy)
            self.assertTrue(result['allowed']);self.assertEqual(result['projected']['attempts'],901);self.assertEqual(result['projected']['seconds'],90000)
    def test_dispatch_without_searches_is_not_blocked_by_the_search_reserve(self):
        self.assertTrue(admit({'searches':120},{},{'attempts':1})['allowed'])
    def test_retry_limits_same_cause_alternating_and_permanent(self):
        failure={'rule_id':'Q1','target_id':'CH1','root_cause_category':'missing'}
        self.assertEqual(decide_retry([failure]*2,failure)['action'],'blocked')
        self.assertEqual(decide_retry([dict(failure,rule_id=str(i)) for i in range(5)],failure)['action'],'blocked')
        self.assertEqual(decide_retry([],dict(failure,kind='permission'))['action'],'blocked')
        self.assertEqual(decide_retry([dict(failure,kind='transient')]*4,dict(failure,kind='transient'))['action'],'failed')
    def test_selective_fields_do_not_nest_previous_summaries(self):
        source={'H1':{'introduced_terms':['a'],'covered_topics':['b'],'constraints_and_caveats':['limit'],'unverified_items':['unknown']},
                'UNRELATED':{'covered_topics':['large unrelated manuscript '*10000]},
                'H4':{'covered_topics':['own'],'constraints_and_caveats':['only two'],'unverified_items':[]}}
        selected=select_handoffs([{'id':'H4','fields':['covered_topics'],'reason':'direct'},
                                  {'id':'H1','fields':['introduced_terms'],'reason':'term'}],source)
        self.assertEqual(selected[1]['payload']['introduced_terms'],['a'])
        self.assertNotIn('covered_topics',selected[1]['payload'])
        self.assertEqual(selected[0]['payload']['constraints_and_caveats'],['only two'])
    def test_oversized_packet_is_recorded_not_blocked(self):
        over=check_budget({'text':'한'*10000},8000)
        self.assertTrue(over['exceeded']);self.assertGreater(over['budgeted_tokens'],over['max_tokens'])
        self.assertFalse(check_budget({'text':'한'},8000)['exceeded'])
    def test_source_anchor_must_exist(self):
        with self.assertRaises(ValidationError): source_slice({'blocks':[{'id':'B1','text':'abc'}]},['B2'])
        self.assertEqual(source_slice({'blocks':[{'id':'B1','text':'abc'}]},['B1'])[0]['text'],'abc')
    def test_transitive_impact_includes_consumed_weak_link(self):
        a={'artifact_id':'A','version':1,'content_hash':'a'*64}
        b={'artifact_id':'B','version':1,'content_hash':'b'*64,'input_refs':[a]}
        c={'artifact_id':'C','version':1,'content_hash':'c'*64,'input_refs':[b]}
        self.assertEqual(set(affected_consumers(a,{'A@1':a,'B@1':b,'C@1':c})),{'B@1','C@1'})
