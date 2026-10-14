import tempfile
import unittest
import zipfile
from pathlib import Path
from tests.support import ROOT
from workflow.runtime.publishing import build_docx
from workflow.runtime.validation import ValidationError

class DocumentElementTests(unittest.TestCase):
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
