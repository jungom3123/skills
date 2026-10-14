import unittest
from tests.support import ROOT
from workflow.runtime.integration import validate_integration
from workflow.runtime.validation import ValidationError

class IntegrationTests(unittest.TestCase):
    def test_missing_reordered_and_modified_blocks_rejected(self):
        ref={'artifact_id':'D1','version':1,'content_hash':'a'*64}
        chapter={'chapter_id':'CH1','blocks':[{'id':'B1','text':'Do not take X','content_type':'hypothetical_example'}, {'id':'B2','text':'Second','content_type':'fiction'}]}
        good={'schema_version':'1.0','chapter_refs':[ref],'blocks':chapter['blocks']}
        self.assertTrue(validate_integration(good,[(ref,chapter)]))
        for broken in (dict(good,chapter_refs=[]),dict(good,blocks=chapter['blocks'][:1]),dict(good,blocks=list(reversed(chapter['blocks']))),dict(good,blocks=[dict(chapter['blocks'][0],text='Take X'),chapter['blocks'][1]])):
            with self.subTest(broken=broken),self.assertRaises(ValidationError): validate_integration(broken,[(ref,chapter)])
