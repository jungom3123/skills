"""Reproducible program tests; records never imply actual Agent or visual QA."""
import argparse
import hashlib
import json
import sys
import unittest
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class EvidenceResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.records=[]
    def addSuccess(self,test):super().addSuccess(test);self.records.append({'test':test.id(),'status':'passed'})
    def addFailure(self,test,err):super().addFailure(test,err);self.records.append({'test':test.id(),'status':'failed','error':self._exc_info_to_string(err,test)})
    def addError(self,test,err):super().addError(test,err);self.records.append({'test':test.id(),'status':'error','error':self._exc_info_to_string(err,test)})
    def addSkip(self,test,reason):super().addSkip(test,reason);self.records.append({'test':test.id(),'status':'not_run','reason':reason})

def flattened(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flattened(item)
        else:yield item

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--fast',action='store_true');parser.add_argument('--output',default='docs/ebook-workflow/evidence/automated-tests.json');args=parser.parse_args()
    tests=list(flattened(unittest.defaultTestLoader.discover(str(ROOT/'tests'),top_level_dir=str(ROOT))))
    excluded=[t.id() for t in tests if args.fast and 'test_simulated_flow' in t.id()]
    selected=unittest.TestSuite(t for t in tests if t.id() not in excluded)
    source_hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'plugins/ebook-workflow').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    result=unittest.TextTestRunner(resultclass=EvidenceResult,verbosity=1).run(selected)
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'kind':'automated_program_tests','python':sys.version,'fast':args.fast,
            'tests_run':result.testsRun,'failed':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),
            'passed':result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),'tests':result.records,
            'excluded':excluded,'source_sha256_at_start':source_hashes,'limitations':['Fake-host flow tests are simulated, not actual subagents.','DOCX XML checks are not rendered-page visual QA.']}
    path=ROOT/args.output;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':sys.exit(main())
