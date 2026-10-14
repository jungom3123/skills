import tempfile
import unittest
from pathlib import Path
from tests.support import brief
from tests.integration.test_storage import submit
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.contracts import canonical,digest
from workflow.runtime.validation import ValidationError

class MaterialTests(unittest.TestCase):
    def test_source_copy_isolated_and_tamper_detected(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'저자 메모.md';source.write_text('제공한 실제 경험',encoding='utf-8')
            data=brief();data['materials']=[{'path':str(source),'purpose':'author_perspective'}]
            c=Coordinator(Path(d)/'book');c.start(data)
            self.assertEqual(len(c.state['materials']),1)
            record=c.state['materials'][0];saved=c.root/record['relative_path']
            self.assertEqual(saved.read_text(encoding='utf-8'),'제공한 실제 경험')
            saved.write_text('changed',encoding='utf-8')
            with self.assertRaises(ValidationError):c.recover()
    def test_invented_author_experience_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE','writer',['chapter_draft']);m=submit(c,t)
            path=c.root/t['submission_dir']/'draft.json'
            data=__import__('json').loads(path.read_bytes());data['blocks'][0]['content_type']='author_experience'
            raw=canonical(data);path.write_bytes(raw);m['files'][0]['content_hash']=digest(raw)
            with self.assertRaises(ValidationError):c.accept(m)
