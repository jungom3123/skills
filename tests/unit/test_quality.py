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

class ProseGateTests(unittest.TestCase):
    def test_reading_rules_are_required_per_review_scope(self):
        from workflow.runtime.quality import editorial_requirements, CHAPTER_READING_RULES, FINAL_READING_RULES
        self.assertEqual(CHAPTER_READING_RULES,{'voice_match','storyline_followed','examples_before_rules','reader_flow','hook_payoff'})
        self.assertEqual(FINAL_READING_RULES,{'voice_match','reader_flow'})
        chapter_rules,scores=editorial_requirements('practical','chapter')
        self.assertTrue({'procedure_feasibility','content_integrity'}|CHAPTER_READING_RULES<=chapter_rules)
        final_rules,_=editorial_requirements('essay','final')
        self.assertTrue({'author_perspective'}|FINAL_READING_RULES<=final_rules)
        self.assertNotIn('hook_payoff',final_rules)
        self.assertEqual(scores,{'clarity','coherence','requirements'})
        with self.assertRaises(ValidationError): evaluate_gates([dict(verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='B1') for r in editorial_requirements('practical','final')[0]])],chapter_rules)
    def test_lint_rejects_urls_and_source_strings_inside_body_text(self):
        from workflow.runtime.quality import lint_prose
        lint_prose([{'id':'B1','text':'기관의 안내에 따르면 비상자금을 먼저 둔다.','content_type':'external_fact','citations':['SEC Investor.gov, 비상자금 안내'],'links':[{'text':'SEC Investor.gov, 비상자금 안내','url':'https://example.org/a'}]}])
        for text in ('자세한 내용은 https://example.org/a 참고.','출처: SEC Investor.gov, 비상자금 안내 에 따르면 그렇다.'):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                lint_prose([{'id':'B1','text':text,'content_type':'external_fact','citations':['SEC Investor.gov, 비상자금 안내']}])
    def test_bible_core_requires_reader_journey_and_voice(self):
        from tests.support import bible_payload
        from workflow.runtime.validation import validate_payload
        validate_payload('book_bible',bible_payload())
        for mutate in (lambda c:c.pop('reader_start'),lambda c:c.pop('through_line'),lambda c:c.pop('voice'),lambda c:c['voice'].pop('sample'),lambda c:c['voice'].pop('register'),lambda c:c['voice'].update(avoid='not a list')):
            payload=bible_payload();mutate(payload['core'])
            with self.subTest(mutate=mutate), self.assertRaises(ValidationError): validate_payload('book_bible',payload)
