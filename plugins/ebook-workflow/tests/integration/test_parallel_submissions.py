import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tests.support import ROOT,brief
from workflow.runtime.coordinator import Coordinator

class ParallelSubmissionTests(unittest.TestCase):
    def test_four_processes_submit_separate_files_single_registrar_accepts(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            task_paths=[]
            for i in range(4):
                t=c.issue(f'TASK-{i}','writer',['chapter_draft'],details={'chapter_id':f'CH0{i+1}'})
                p=c.root/t['submission_dir']/'task.json'
                p.write_text(json.dumps({'task':t,'brief':c.state['brief'],'run_id':c.state['run_id']}),encoding='utf-8');task_paths.append(str(p))
            script='''import sys,json
from pathlib import Path
from workflow.runtime.coordinator import Coordinator
from tests.integration.test_storage import submit
c=Coordinator(sys.argv[1]);i=sys.argv[2]
data=json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'));c.state=data
task=data['task']
manifest=submit(c,task)
(c.root/task['submission_dir']/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
'''
            env=dict(os.environ,PYTHONPATH=str(ROOT/'plugins/ebook-workflow')+os.pathsep+str(ROOT))
            workers=[subprocess.Popen([sys.executable,'-c',script,d,str(i),task_paths[i]],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) for i in range(4)]
            results=[]
            try:
                for worker in workers:
                    out,err=worker.communicate(timeout=30);results.append((worker.returncode,err))
            finally:
                for worker in workers:
                    if worker.poll() is None: worker.kill();worker.communicate()
            for code,err in results:self.assertEqual(code,0,err)
            self.assertEqual(c.recover()['artifacts'],{})
            for i in range(4):
                task=c.state['tasks'][f'TASK-{i}'];c.accept(json.loads((c.root/task['submission_dir']/'manifest.json').read_text()))
            self.assertEqual(len(c.recover()['artifacts']),4)
