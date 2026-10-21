import unittest
from tests.support import ROOT, bible_payload, blueprint_payload
from workflow.runtime.validation import ValidationError, validate_payload
from workflow.runtime.quality import OUTLINE_RULES, check_design_payload, check_draft_structure

class OutlineContractTests(unittest.TestCase):
    def test_bible_requires_outline_matching_chapter_order(self):
        validate_payload('book_bible',bible_payload());check_design_payload('book_bible',bible_payload())
        missing=bible_payload();del missing['outline']
        with self.assertRaises(ValidationError): validate_payload('book_bible',missing)
        bare=bible_payload();bare['outline'][0]['keywords']=[]
        with self.assertRaises(ValidationError): validate_payload('book_bible',bare)
        reordered=bible_payload();reordered['outline'].reverse()
        with self.assertRaises(ValidationError): check_design_payload('book_bible',reordered)

    def test_blueprint_requires_storyline_keywords_and_ordered_sections(self):
        validate_payload('chapter_blueprint',blueprint_payload('CH01'));check_design_payload('chapter_blueprint',blueprint_payload('CH01'))
        for mutate in (lambda p:p.pop('storyline'),lambda p:p['storyline'].pop('payoff'),lambda p:p['storyline'].update(beats=['하나']),
                       lambda p:p.update(keywords=[]),lambda p:p.update(sections=[]),lambda p:p['sections'][0].pop('storyline'),
                       lambda p:p['sections'][0].update(section_id='CH01-1')):
            payload=blueprint_payload('CH01');mutate(payload)
            with self.subTest(mutate=mutate), self.assertRaises(ValidationError): validate_payload('chapter_blueprint',payload)
        for mutate in (lambda p:p['sections'][1].update(section_id='CH01-S03'),lambda p:p['sections'][0].update(section_id='CH02-S01'),
                       lambda p:p['sections'][1].update(section_id='CH01-S01')):
            payload=blueprint_payload('CH01');mutate(payload)
            with self.subTest(mutate=mutate), self.assertRaises(ValidationError): check_design_payload('chapter_blueprint',payload)

    def test_draft_headings_must_follow_blueprint_sections(self):
        sections=blueprint_payload('CH01')['sections']
        heading=lambda t:{'id':'H-'+t,'text':t,'content_type':'author_view','heading_level':2}
        body={'id':'B1','text':'본문','content_type':'author_view'}
        check_draft_structure([heading('절 하나'),body,heading('절 둘'),body],sections)
        for blocks in ([heading('절 하나'),body],[heading('절 둘'),heading('절 하나')],[heading('절 하나'),heading('다른 절'),heading('절 둘')],[body]):
            with self.subTest(blocks=blocks), self.assertRaises(ValidationError): check_draft_structure(blocks,sections)
        check_draft_structure([body],None)  # no blueprint in the task: nothing to compare

    def test_outline_rules_are_named(self):
        self.assertEqual(OUTLINE_RULES,{'storyline_arc','section_progression','keyword_coverage','reader_fit'})
