import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tests.support import ROOT, brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.storage import ProjectLock
from workflow.runtime.validation import ValidationError

class CrashTests(unittest.TestCase):
    def run_child(self,root,script):
        env=dict(os.environ,PYTHONPATH=str(ROOT/'plugins'/'ebook-workflow')+os.pathsep+str(ROOT))
        return subprocess.run([sys.executable,'-c',script,str(root)],env=env,capture_output=True,text=True,timeout=20)
    def test_process_exit_after_commit_before_index_replays(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            script="""import sys,os
from workflow.runtime.coordinator import Coordinator
import workflow.runtime.storage as s
c=Coordinator(sys.argv[1]); original=s.atomic_write
def write(path,data):
    if path.name=='state.json': os._exit(73)
    original(path,data)
s.atomic_write=write
c.issue('TASK-CRASH','writer',['chapter_draft'])
"""
            result=self.run_child(d,script); self.assertEqual(result.returncode,73,result.stderr)
            self.assertIn('TASK-CRASH',Coordinator(d).recover()['tasks'])
    def test_process_exit_before_journal_commit_keeps_old_state(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            script="""import sys,os
from workflow.runtime.coordinator import Coordinator
import workflow.runtime.storage as s
c=Coordinator(sys.argv[1]); original=s.atomic_write
def write(path,data):
    if path.parent.name=='journal': os._exit(74)
    original(path,data)
s.atomic_write=write
c.issue('TASK-CRASH','writer',['chapter_draft'])
"""
            result=self.run_child(d,script); self.assertEqual(result.returncode,74,result.stderr)
            self.assertNotIn('TASK-CRASH',Coordinator(d).recover()['tasks'])
    def test_cross_process_lock(self):
        with tempfile.TemporaryDirectory() as d, ProjectLock(d):
            result=self.run_child(d,"from workflow.runtime.coordinator import Coordinator; import sys; Coordinator(sys.argv[1]).recover()")
            self.assertNotEqual(result.returncode,0)
            self.assertIn('coordinator lock held',result.stderr)
