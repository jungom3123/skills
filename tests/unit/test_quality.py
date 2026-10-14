import unittest
from tests.support import ROOT
from workflow.runtime.interview import validate_interview, can_synthesize
from workflow.runtime.research import validate_research_asset
from workflow.runtime.quality import sample_claims, evaluate_gates, review_coverage
from workflow.runtime.validation import ValidationError

class QualityTests(unittest.TestCase):
    def interview_fixture(self):
        topics=['situation','problem','attempts','priority','knowledge','constraints','materials','success']
        return dict(schema_version='1.0',persona_id='P1',persona_version='1.0',skill_version='1.0',data_type='simulated_interview',
                    transcript=[dict(turn_id=f'T{i}',topic=t,question='Q',answer='simulated A') for i,t in enumerate(topics)],
                    findings=[dict(finding_id='F1',problem='unverified effect hypothesis',evidence_type='simulated_statement',validation_status='hypothesis',evidence_turn_ids=['T0'])],open_questions=[])
    def test_interview_cannot_cite_nonexistent_answer(self):
        record=self.interview_fixture();validate_interview(record,{'persona_id':'P1'})
        record['findings'][0]['evidence_turn_ids']=['OTHER-PERSON-T999']
        with self.assertRaises(ValidationError):validate_interview(record,{'persona_id':'P1'})
    def test_simulated_effect_cannot_be_promoted_to_verified_fact(self):
        record=self.interview_fixture();record['findings'][0]['validation_status']='verified'
        with self.assertRaises(ValidationError):validate_interview(record,{'persona_id':'P1'})
    def test_incomplete_interview_not_counted(self):
        with self.assertRaises(ValidationError): validate_interview({'persona_id':'P1','transcript':[]},{'persona_id':'P1'})
        self.assertFalse(can_synthesize([{'persona_id':f'P{i}','valid':True} for i in range(9)]))
        self.assertFalse(can_synthesize([{'persona_id':'P1','valid':True} for _ in range(10)]))
    def test_search_summary_cannot_verify_claim(self):
        asset=dict(schema_version='1.0',asset_id='R1',title='Search snippet',source_url_or_path='https://example.com',
                   access_status='unavailable',evidence_locators=[],supported_claims=['C1'],limitations=[],usage_rights='unknown')
        with self.assertRaises(ValidationError): validate_research_asset(asset)
    def test_sampling_small_populations_and_reproducible_seed(self):
        claims=[dict(id=f'C{i}',chapter_id='CH1',risk='low',content_type='external_fact') for i in range(20)]
        a=sample_claims(claims,7); self.assertEqual(len(a['selected_ids']),3)
        self.assertEqual(a,sample_claims(claims,7))
        self.assertEqual(len(sample_claims(claims[:2],7)['selected_ids']),2)
        claims[0]['risk']='high'; self.assertIn('C0',sample_claims(claims,7)['selected_ids'])
        self.assertEqual(len(sample_claims(claims,7,expand=[('CH1','low')])['selected_ids']),20)
    def test_high_average_does_not_override_blocker(self):
        with self.assertRaises(ValidationError): evaluate_gates([dict(verdict='pass',rules=[dict(id='Q1',severity='critical',passed=False,evidence='B1')],scores={'clarity':4})])
        with self.assertRaises(ValidationError): evaluate_gates([])
        with self.assertRaises(ValidationError): evaluate_gates([dict(verdict='pass',rules=[dict(id='arbitrary',severity='minor',passed=True,evidence='B1')])],required_rules={'content_integrity'},required_scores={'clarity'})
    def test_coverage_requires_all_blocks_on_exact_version(self):
        ref=dict(artifact_id='D1',version=1,content_hash='a'*64)
        report=dict(verdict='pass',target_refs=[ref],coverage=['B1'])
        self.assertFalse(review_coverage(ref,['B1','B2'],[report])['complete'])
        report['coverage'].append('B2'); self.assertTrue(review_coverage(ref,['B1','B2'],[report])['complete'])
        ref['version']=2
        self.assertFalse(review_coverage(dict(ref,content_hash='b'*64),['B1','B2'],[report])['complete'])
