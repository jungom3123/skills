import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tests.support import ROOT,brief

class CLITests(unittest.TestCase):
    def test_unicode_output_is_utf8_even_under_legacy_console_encoding(self):
        with tempfile.TemporaryDirectory() as d:
            payload=Path(d)/'brief.json';data=brief();data['topic']='메모 — 질문 ✨'
            payload.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
            result=subprocess.run([sys.executable,str(ROOT/'plugins/ebook-workflow/scripts/ebook_workflow.py'),'start','--project-root',str(Path(d)/'project'),'--payload',str(payload)],capture_output=True,env=__import__('os').environ|{'PYTHONIOENCODING':'cp949'},timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout.decode('utf-8'))['brief']['topic'],data['topic'])

    def test_preflight_describes_the_claude_code_host(self):
        import os
        result=subprocess.run([sys.executable,str(ROOT/'plugins/ebook-workflow/scripts/ebook_workflow.py'),'preflight','--project-root',str(ROOT/'tmp')],capture_output=True,encoding='utf-8',timeout=20,env=os.environ|{'PYTHONIOENCODING':'utf-8','CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS':'8'})
        self.assertEqual(result.returncode,0,result.stderr);data=json.loads(result.stdout)
        self.assertEqual(data['host_adapter'],'Claude Code Agent tool required; not callable from Python')
        self.assertEqual(data['max_concurrent_subagents_env'],8)
        self.assertNotIn('Codex',json.dumps(data))

    def test_extra_context_request_still_honours_the_callers_token_cap(self):
        import importlib.util
        from tests.integration.test_storage import submit
        from workflow.runtime.coordinator import Coordinator
        from workflow.runtime.validation import ValidationError
        spec=importlib.util.spec_from_file_location('ebook_workflow_cli',ROOT/'plugins/ebook-workflow/scripts/ebook_workflow.py');cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());ref=c.accept(submit(c,c.issue('WRITE-1','writer',['chapter_draft'])))[0]
            c.issue('EDIT-1','editor',['qa_report'],input_refs=[ref])
            ask=lambda cap:cli.execute('request-context',d,{'task_id':'EDIT-1','ref':ref,'anchors':['CH01-B01'],'reason':'check','max_tokens':cap})
            with self.assertRaisesRegex(ValidationError,'context budget exceeded'):ask(1)
            self.assertFalse(ask(2000)['budget']['exceeded'])
            with self.assertRaisesRegex(ValidationError,'context budget exceeded'):ask(1)

    def test_start_status_pause_resume_from_new_processes(self):
        script=ROOT/'plugins/ebook-workflow/scripts/ebook_workflow.py'
        with tempfile.TemporaryDirectory() as d:
            payload=Path(d)/'brief.json'; payload.write_text(json.dumps(brief()),encoding='utf-8')
            root=Path(d)/'별도 제작 폴더'
            def run(command,*args):
                result=subprocess.run([sys.executable,str(script),command,'--project-root',str(root),*args],capture_output=True,encoding='utf-8',timeout=20,env=__import__('os').environ|{'PYTHONIOENCODING':'utf-8'})
                self.assertEqual(result.returncode,0,result.stderr)
                return json.loads(result.stdout)
            started=run('start','--payload',str(payload))
            self.assertEqual(run('status')['run_id'],started['run_id'])
            self.assertEqual(run('pause')['status'],'paused')
            self.assertEqual(run('resume')['status'],'running')
            self.assertEqual(run('next')['details']['mode'],'persona_design')
