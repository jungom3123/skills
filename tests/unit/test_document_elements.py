import tempfile
import unittest
import zipfile
from pathlib import Path
from tests.support import ROOT
from workflow.runtime.publishing import build_docx
from workflow.runtime.validation import ValidationError

class DocumentElementTests(unittest.TestCase):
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
