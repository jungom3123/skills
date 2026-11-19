import tempfile
import unittest
import zipfile
from pathlib import Path
from tests.support import ROOT
from workflow.runtime.publishing import build_docx
from workflow.runtime.validation import ValidationError

class DocumentElementTests(unittest.TestCase):
    def test_pretendard_covers_all_document_styles_without_theme_overrides(self):
        from docx import Document
        from docx.oxml.ns import qn
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'book.docx'
            build_docx({'blocks': [{'id': 'B1', 'text': '본문 ABC 123', 'footnotes': ['각주']} ]}, path)
            document = Document(path)
            for name in ('Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Heading 3',
                         'TOC Heading', 'TOC 1', 'TOC 2', 'TOC 3', 'Table Grid',
                         'Footnote Text', 'Footnote Reference'):
                with self.subTest(style=name):
                    self.assertIn(name, document.styles)
                    fonts = document.styles[name].element.get_or_add_rPr().rFonts
                    self.assertIsNotNone(fonts)
                    for script in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
                        self.assertEqual(fonts.get(qn('w:' + script)), 'Pretendard')
                    self.assertFalse(any('theme' in key.lower() for key in fonts.attrib))
            defaults = document.styles.element.xpath('./w:docDefaults/w:rPrDefault/w:rPr/w:rFonts')[0]
            self.assertEqual(defaults.get(qn('w:eastAsia')), 'Pretendard')
            self.assertFalse(any('theme' in key.lower() for key in defaults.attrib))
            for fonts in document.styles.element.xpath('.//w:rFonts'):
                self.assertFalse(any('theme' in key.lower() for key in fonts.attrib))

    def test_toc_label_is_not_a_chapter_heading(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'book.docx'
            build_docx({'blocks': [{'id': 'H1', 'text': '첫 장', 'heading_level': 1}]}, path)
            document = Document(path)
            self.assertEqual(document.paragraphs[0].style.name, 'TOC Heading')
            self.assertEqual(document.paragraphs[2].style.name, 'Heading 1')

    def test_footnote_has_a_number_and_reference_style(self):
        from lxml import etree
        namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'book.docx'
            build_docx({'blocks': [{'id': 'B1', 'text': '각주 본문', 'footnotes': ['각주 설명']}]}, path)
            with zipfile.ZipFile(path) as archive:
                notes = etree.fromstring(archive.read('word/footnotes.xml'))
                main = etree.fromstring(archive.read('word/document.xml'))
                self.assertEqual(len(notes.xpath('//w:footnote[@w:id="1"]//w:footnoteRef', namespaces=namespace)), 1)
                self.assertEqual(len(main.xpath('//w:r[w:footnoteReference]/w:rPr/w:rStyle[@w:val="FootnoteReference"]', namespaces=namespace)), 1)

    def test_long_table_repeats_its_header(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'book.docx'
            build_docx({'blocks': [{'id': 'T1', 'text': '표', 'table': [['이름', '값'], ['항목', '1']]}]}, path)
            table = Document(path).tables[0]
            self.assertEqual(len(table.rows[0]._tr.xpath('./w:trPr/w:tblHeader')), 1)

    def test_ragged_table_rejected_instead_of_losing_cells(self):
        with tempfile.TemporaryDirectory() as d:
            block={'id':'B1','text':'표','content_type':'hypothetical_example','table':[['a'],['b','lost']]}
            with self.assertRaises(ValidationError): build_docx({'blocks':[block]},Path(d)/'book.docx')
    def test_links_footnotes_table_text_and_toc_survive_docx(self):
        with tempfile.TemporaryDirectory() as d:
            blocks=[{'id':'H1','text':'제1장','content_type':'fiction','heading_level':1},
                    {'id':'B1','text':'본문과 근거','content_type':'hypothetical_example','links':[{'text':'출처','url':'https://example.com/source'}],'footnotes':['시험용 각주']},
                    {'id':'B2','text':'표 설명','content_type':'hypothetical_example','table':[['항목','값'],['내용','42']]}]
            path=Path(d)/'book.docx';build_docx({'blocks':blocks,'include_toc':True},path)
            with zipfile.ZipFile(path) as z:
                xml=z.read('word/document.xml').decode()
                self.assertIn('hyperlink',xml);self.assertIn('footnoteReference',xml)
                self.assertIn('TOC',xml);self.assertIn('표 설명',xml);self.assertIn('42',xml)
                self.assertIn('시험용 각주',z.read('word/footnotes.xml').decode())

class SourceAppendixTests(unittest.TestCase):
    BLOCKS=[{'id':'H1','text':'제1장','content_type':'author_view','heading_level':1,'citations':['머리글 출처']},
            {'id':'B1','text':'첫 문단','content_type':'external_fact','citations':['SEC, 비상자금 안내'],'links':[{'text':'SEC, 비상자금 안내','url':'https://example.org/a'}]},
            {'id':'B2','text':'둘째 문단','content_type':'external_fact','citations':['FINRA, 위험 감수'],'links':[{'text':'연습 자료','url':'https://example.org/practice'},{'text':'FINRA, 위험 감수','url':'https://example.org/b'}]},
            {'id':'B3','text':'셋째 문단','content_type':'external_fact','citations':['SEC, 비상자금 안내'],'footnotes':['설명 각주']}]
    def test_sources_move_to_a_numbered_appendix_with_superscript_markers(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'book.docx';build_docx({'blocks':self.BLOCKS,'include_toc':False},path)
            doc=Document(path);paragraphs=doc.paragraphs
            texts=[p.text for p in paragraphs]
            self.assertEqual(texts.count('출처 및 참고자료'),1);appendix=texts.index('출처 및 참고자료')
            body=paragraphs[:appendix]
            for citation in ('머리글 출처','SEC, 비상자금 안내','FINRA, 위험 감수'):
                self.assertFalse(any(p.text.strip()==citation for p in body),citation)
            self.assertEqual([p.text for p in body if p.text],['제1장','첫 문단[2]','둘째 문단연습 자료[3]','셋째 문단[2]'])
            superscripts=[r.text for p in body for r in p.runs if r.font.superscript]
            self.assertEqual(superscripts,['[2]','[3]','[2]'])
            heading=paragraphs[appendix]
            self.assertEqual(heading.style.name,'Heading 1');self.assertTrue(heading.paragraph_format.page_break_before)
            entries=[p.text for p in paragraphs[appendix+1:] if p.text]
            self.assertEqual(entries,['1. 머리글 출처','2. SEC, 비상자금 안내 — https://example.org/a','3. FINRA, 위험 감수 — https://example.org/b'])
            with zipfile.ZipFile(path) as z:
                xml=z.read('word/document.xml').decode()
                self.assertEqual(xml.count('<w:hyperlink'),3)  # resource link in body + two source urls
                self.assertNotIn('https://example.org/a</w:t>',xml.split('출처 및 참고자료')[0])
    def test_no_sources_means_no_appendix(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'book.docx';build_docx({'blocks':[{'id':'B1','text':'본문','content_type':'author_view','links':[{'text':'링크','url':'https://example.org/x'}]}],'include_toc':False},path)
            texts=[p.text for p in Document(path).paragraphs]
            self.assertNotIn('출처 및 참고자료',texts);self.assertEqual([t for t in texts if t],['본문링크'])
