import unittest
from tests.support import ROOT
from workflow.runtime.claim_cache import verification_key

class ClaimCacheTests(unittest.TestCase):
    def test_only_same_claim_conditions_time_and_source_can_reuse(self):
        claim={'id':'C1','text':'A factual claim','scope':'specified population','conditions':['condition A'],'as_of':'2026-10-14'}
        source={'artifact_id':'SOURCE','version':1,'content_hash':'a'*64}
        key=verification_key(claim,[source])
        self.assertEqual(key,verification_key(dict(claim,id='OTHER-CHAPTER-CLAIM'),[source]))
        self.assertNotEqual(key,verification_key(dict(claim,as_of='2026-10-15'),[source]))
        self.assertNotEqual(key,verification_key(dict(claim,conditions=['different']),[source]))
        self.assertNotEqual(key,verification_key(claim,[dict(source,version=2)]))
        self.assertIsNone(verification_key({'id':'C1','text':'A factual claim'},[source]))
