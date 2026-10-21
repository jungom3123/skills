import unittest
from tests.support import ROOT
from workflow.runtime.bibliography import collect, markers, consumed_links, expected_parts, check_ordered_text, BIBLIOGRAPHY_TITLE
from workflow.runtime.validation import ValidationError

BLOCKS=[{'id':'H1','text':'제1장','content_type':'author_view','heading_level':1,'citations':['머리글 출처']},
        {'id':'B1','text':'첫 문단','content_type':'external_fact','citations':['SEC, 비상자금 안내'],'links':[{'text':'SEC, 비상자금 안내','url':'https://example.org/a'}]},
        {'id':'B2','text':'둘째 문단','content_type':'external_fact','citations':['FINRA, 위험 감수'],'links':[{'text':'원문 보기','url':'https://example.org/b'}]},
        {'id':'B3','text':'셋째 문단','content_type':'external_fact','citations':['SEC, 비상자금 안내','FINRA, 위험 감수'],'links':[{'text':'연습 자료','url':'https://example.org/practice'}],'table':[['항목','값'],['a','1']]}]

class BibliographyTests(unittest.TestCase):
    def test_sources_are_numbered_once_in_first_appearance_order(self):
        entries=collect(BLOCKS)
        self.assertEqual([(e['number'],e['text'],e['url']) for e in entries],
                         [(1,'머리글 출처',None),(2,'SEC, 비상자금 안내','https://example.org/a'),(3,'FINRA, 위험 감수','https://example.org/b')])
        self.assertEqual(markers(BLOCKS[1],entries),[2]);self.assertEqual(markers(BLOCKS[3],entries),[2,3]);self.assertEqual(markers(BLOCKS[0],entries),[])
        self.assertEqual(consumed_links(BLOCKS[1],entries),{'https://example.org/a'});self.assertEqual(consumed_links(BLOCKS[2],entries),{'https://example.org/b'})
        self.assertEqual(consumed_links(BLOCKS[3],entries),set())
        self.assertEqual(collect([{'id':'B','text':'x','content_type':'author_view'}]),[])
    def test_expected_parts_cover_body_then_appendix(self):
        parts=expected_parts({'blocks':BLOCKS})
        self.assertEqual(parts[:6],[('H1','제1장'),('B1','첫 문단'),('B2','둘째 문단'),('B3','셋째 문단'),('B3','항목'),('B3','값')])
        self.assertEqual(parts[6:8],[('B3','a'),('B3','1')])
        self.assertEqual(parts[-6:],[(BIBLIOGRAPHY_TITLE,BIBLIOGRAPHY_TITLE),('source-1','1. 머리글 출처'),('source-2','2. SEC, 비상자금 안내'),('source-2','https://example.org/a'),('source-3','3. FINRA, 위험 감수'),('source-3','https://example.org/b')])
        self.assertEqual(expected_parts({'blocks':[]}),[])
        self.assertEqual(expected_parts({'blocks':[{'id':'B','text':'본문','content_type':'author_view'}]}),[('B','본문')])
    def test_rendered_text_must_contain_body_and_appendix_in_order(self):
        parts=expected_parts({'blocks':BLOCKS})
        rendered='목차 제1장 첫 문단[2] 둘째 문단[3] 셋째 문단[2][3] 항목 값 a 1 출처 및 참고자료 1. 머리글 출처 2. SEC, 비상자금 안내 https://example.org/a 3. FINRA, 위험 감수 https://example.org/b'
        check_ordered_text(rendered,parts)
        for broken in (rendered.replace('3. FINRA, 위험 감수 ',''),rendered.replace('https://example.org/a',''),rendered.replace('출처 및 참고자료','참고')):
            with self.subTest(broken=broken), self.assertRaises(ValidationError): check_ordered_text(broken,parts)
        with self.assertRaises(ValidationError): check_ordered_text('둘째 문단 첫 문단 셋째 문단 항목 값 a 1 출처 및 참고자료 1. 머리글 출처 2. SEC, 비상자금 안내 https://example.org/a 3. FINRA, 위험 감수 https://example.org/b',parts)
