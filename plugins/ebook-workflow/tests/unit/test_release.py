import tempfile
import unittest
from pathlib import Path
from tests.support import ROOT
from workflow.runtime.publishing import render_docx, freeze_manuscript
from workflow.runtime.release import validate_page_review, validate_approval
from workflow.runtime.release import validate_render_files
from workflow.runtime.contracts import digest
from workflow.runtime.validation import ValidationError

class ReleaseTests(unittest.TestCase):
    def test_every_page_must_have_visual_review(self):
        with self.assertRaises(ValidationError): validate_page_review({'pages':[]},[])
        render={'pages':[{'page':1,'hash':'a'},{'page':2,'hash':'b'}]}
        with self.assertRaises(ValidationError): validate_page_review(render,[{'page':1,'hash':'a','passed':True,'evidence':'visually inspected'}])
        self.assertTrue(validate_page_review(render,[{'page':i,'hash':h,'passed':True,'evidence':'visually inspected'} for i,h in [(1,'a'),(2,'b')]]))
    def test_auto_approval_and_wrong_hash_rejected(self):
        release={'release_id':'R1','manifest_hash':'a'*64}
        with self.assertRaises(ValidationError): validate_approval(release,{'source':'agent','manifest_hash':'a'*64})
        with self.assertRaises(ValidationError): validate_approval(release,{'source':'human','manifest_hash':'b'*64,'message':'approve','event_id':'user-turn-1'})
    def test_missing_renderer_fails_instead_of_fake_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValidationError): render_docx(Path(d)/'missing.docx',Path(d)/'out',renderer='missing')

    def test_arbitrary_bytes_are_not_documents_even_with_matching_hashes(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);render={'pages':[]}
            for kind in ('docx','pdf'):
                p=root/('book.'+kind);p.write_bytes(b'not a document')
                render[kind+'_path']=str(p);render[kind+'_hash']=digest(p.read_bytes())
            with self.assertRaises(ValidationError):validate_render_files(SimpleNamespace(root=root),render,{'blocks':[]})
