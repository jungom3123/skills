import unittest
from tests.support import ROOT
from workflow.runtime.naming import expected_outputs, scope_of, qa_variant, variable_prefix, check_variable_ids
from workflow.runtime.validation import ValidationError, validate_payload

def task(role, kinds, task_id='T', **details):
    return dict(task_id=task_id, role=role, output_types=kinds, details=details)

class NamingTests(unittest.TestCase):
    def test_scope_prefers_chapter_then_persona_then_book(self):
        self.assertEqual(scope_of(task('writer',[],chapter_id='CH03')),'CH03')
        self.assertEqual(scope_of(task('interview',[],task={'persona':{'persona_id':'PERSONA-02'}})),'PERSONA-02')
        self.assertEqual(scope_of(task('architect',[])),'BOOK')

    def test_fixed_outputs_get_type_scope_qualifier_ids(self):
        ids=lambda t:[a['artifact_id'] for a in expected_outputs(t)]
        self.assertEqual(ids(task('interview',['persona_set'])),['PERSONA-SET'])
        self.assertEqual(ids(task('architect',['book_bible','dependency_plan'])),['BOOK-BIBLE','DEPENDENCY-PLAN'])
        self.assertEqual(ids(task('architect',['chapter_blueprint'],chapter_id='CH03')),['CHAPTER-BLUEPRINT-CH03'])
        self.assertEqual(ids(task('writer',['chapter_draft','handoff_summary','claim_register'],chapter_id='CH03')),
                         ['CHAPTER-DRAFT-CH03','HANDOFF-SUMMARY-CH03','CLAIM-REGISTER-CH03'])
        persona={'persona':{'persona_id':'PERSONA-01'}}
        self.assertEqual(ids(task('interview',['interview_questions'],task=dict(persona,mode='Q'))),['INTERVIEW-QUESTIONS-PERSONA-01-INITIAL'])
        self.assertEqual(ids(task('interview',['interview_answers'],task=dict(persona,mode='A'))),['INTERVIEW-ANSWERS-PERSONA-01-INITIAL'])
        self.assertEqual(ids(task('interview',['interview_questions'],task=dict(persona,mode='F'))),['INTERVIEW-QUESTIONS-PERSONA-01-FOLLOWUP'])
        self.assertEqual(ids(task('interview',['interview_record'],task=dict(persona,mode='R'))),['INTERVIEW-RECORD-PERSONA-01'])
        self.assertEqual(ids(task('integrator',['integrated_manuscript'])),['INTEGRATED-MANUSCRIPT'])

    def test_qa_reports_use_variant_and_optional_index(self):
        ids=lambda t:[a['artifact_id'] for a in expected_outputs(t)]
        self.assertEqual(ids(task('editor',['qa_report'],chapter_id='CH03')),['QA-REPORT-CH03-EDITOR'])
        self.assertEqual(ids(task('fact-checker',['qa_report'],chapter_id='CH03')),['QA-REPORT-CH03-FACT'])
        self.assertEqual(ids(task('editor',['qa_report'],qa_variant='OUTLINE')),['QA-REPORT-BOOK-OUTLINE'])
        self.assertEqual(ids(task('editor',['qa_report'],qa_variant='FINAL',qa_index=12)),['QA-REPORT-BOOK-FINAL-012'])
        self.assertEqual(ids(task('editor',['qa_report'],qa_variant='INTERVIEW',task={'persona':{'persona_id':'PERSONA-07'}})),['QA-REPORT-PERSONA-07-INTERVIEW'])
        self.assertEqual(qa_variant(task('integrator',['qa_report'])),'STRUCTURE')
        self.assertEqual(qa_variant(task('publisher',['qa_report'])),'PUBLICATION')

    def test_variable_kinds_are_not_fixed_and_have_prefixes(self):
        t=task('research',['research_asset'],task_id='RESEARCH-CH02',chapter_id='CH02')
        self.assertEqual(expected_outputs(t),[])
        self.assertEqual(variable_prefix('research_asset',t),'RESEARCH-ASSET-CH02-')
        self.assertEqual(variable_prefix('context_request',task('writer',['chapter_draft'],task_id='WRITE-CH02')),'CONTEXT-REQUEST-WRITE-CH02-')
        self.assertEqual(variable_prefix('research_asset',task('fact-checker',['qa_report','research_asset'])),'RESEARCH-ASSET-BOOK-')

    def test_variable_ids_are_contiguous_and_keep_existing(self):
        prefix='RESEARCH-ASSET-CH02-'
        own={'RESEARCH-ASSET-CH02-001','RESEARCH-ASSET-CH02-002'}
        check_variable_ids(prefix,['RESEARCH-ASSET-CH02-001','RESEARCH-ASSET-CH02-002'])
        check_variable_ids(prefix,['RESEARCH-ASSET-CH02-002','RESEARCH-ASSET-CH02-001','RESEARCH-ASSET-CH02-003'],own,own)
        check_variable_ids(prefix,['RESEARCH-ASSET-CH02-003'],set(),own)  # another task continues the numbering
        for ids,existing,registered in [(['RESEARCH-ASSET-CH02-002'],set(),set()),(['RESEARCH-ASSET-CH02-001','RESEARCH-ASSET-CH02-003'],set(),set()),
                             (['RESEARCH-ASSET-CH02-001'],own,own),(['RESEARCH-ASSET-CH02-002'],set(),own),(['RESEARCH-ASSET-CH02-004'],set(),own),
                             (['SOURCES-CH02'],set(),set()),(['RESEARCH-ASSET-CH02-1'],set(),set())]:
            with self.subTest(ids=ids), self.assertRaises(ValidationError): check_variable_ids(prefix,ids,existing,registered)

    def test_persona_and_chapter_identifiers_follow_formats(self):
        with self.assertRaises(ValidationError):
            validate_payload('persona_set',{'schema_version':'1.0','personas':[{'persona_id':'P0'}]})
        validate_payload('persona_set',{'schema_version':'1.0','personas':[{'persona_id':'PERSONA-01'}]})
        with self.assertRaises(ValidationError):
            validate_payload('dependency_plan',{'schema_version':'1.0','chapters':[{'chapter_id':'CH1','requires_actual':[],'context_links':[]}]})
        validate_payload('dependency_plan',{'schema_version':'1.0','chapters':[{'chapter_id':'CH01','requires_actual':[],'context_links':[]}]})
