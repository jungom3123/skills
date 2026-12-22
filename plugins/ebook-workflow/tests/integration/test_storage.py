import json
import tempfile
import unittest
from pathlib import Path
from tests.support import brief
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.contracts import digest, canonical
from workflow.runtime.storage import safe_path, ProjectLock
from workflow.runtime.validation import ValidationError


def submit(c, task, artifact_id=None):
    artifact_id=artifact_id or task['expected_artifacts'][0]['artifact_id']
    chapter=task['details'].get('chapter_id','CH01')
    payload={'schema_version':'1.0','chapter_id':chapter,'blocks':[{'id':'CH01-B01','text':'가상 예시입니다.','content_type':'hypothetical_example'}]}
    raw=canonical(payload)
    path=c.root/task['submission_dir']/'draft.json'; path.write_bytes(raw)
    return dict(submission_id='SUB-'+task['attempt_id'],book_id=c.state['brief']['book_id'],
                run_id=c.state['run_id'],task_id=task['task_id'],attempt_id=task['attempt_id'],
                files=[dict(artifact_id=artifact_id,artifact_type='chapter_draft',relative_path='draft.json',content_hash=digest(raw),media_type='application/json')])

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)/'한글 project'
        self.c=Coordinator(self.root); self.c.start(brief())
    def tearDown(self): self.tmp.cleanup()
    def task(self,name='WRITE-1'):
        return self.c.issue(name,'writer',['chapter_draft'])
    def test_duplicate_submission_is_idempotent_and_recovery_ignores_index(self):
        task=self.task(); m=submit(self.c,task)
        a=self.c.accept(m); b=self.c.accept(m)
        self.assertEqual(a,b); self.assertEqual(len(self.c.state['artifacts']),1)
        (self.root/'.workflow'/'state.json').write_text('broken')
        recovered=Coordinator(self.root).recover()
        self.assertEqual(len(recovered['artifacts']),1)
    def test_second_active_run_and_lock_are_blocked(self):
        with self.assertRaises(ValidationError): Coordinator(self.root).start(brief())
        with ProjectLock(self.root):
            with self.assertRaises(ValidationError):
                with ProjectLock(self.root): pass
    def test_legacy_run_recovers_pinned_policy_without_restarting(self):
        original=self.c.state['run_id']
        with self.c.transaction('legacy fixture'):
            self.c.state.pop('policy_snapshot');self.c.state.pop('policy_hash')
        c=Coordinator(self.root);state=c.recover()
        self.assertEqual(state['run_id'],original)
        self.assertEqual(state['policy_snapshot']['resources']['max_root_dispatched_task_attempts'],200)
        self.assertEqual(state['policy_snapshot']['concurrency']['max_active_subagents'],4)
        self.assertTrue(any(d.get('migration')=='legacy_v1_policy_snapshot' for d in state['decisions']))
    def test_old_attempt_and_cancelled_task_are_not_accepted(self):
        task=self.task(); m=submit(self.c,task)
        self.c.cancel(task['task_id'])
        with self.assertRaises(ValidationError): self.c.accept(m)
    def test_tamper_is_detected_before_next_commit(self):
        task=self.task(); refs=self.c.accept(submit(self.c,task))
        artifact=self.c.state['artifacts'][f"{refs[0]['artifact_id']}@1"]
        (self.root/artifact['relative_path']).write_text('tampered')
        with self.assertRaises(ValidationError): self.c.issue('NEXT','editor',['qa_report'])
    def test_unsafe_paths_rejected(self):
        for path in ('../escape','C:/escape','file:stream','CON','bad.','a\\..\\b','/tmp/x'):
            with self.subTest(path=path), self.assertRaises(ValidationError): safe_path(self.root,path)
    def test_hash_mismatch_not_registered(self):
        task=self.task(); m=submit(self.c,task); m['files'][0]['content_hash']='0'*64
        with self.assertRaises(ValidationError): self.c.accept(m)
        self.assertEqual(self.c.state['artifacts'],{})
    def test_missing_hash_is_filled_by_the_coordinator(self):
        task=self.task(); m=submit(self.c,task); expected=m['files'][0].pop('content_hash')
        refs=self.c.accept(m)
        self.assertEqual(refs[0]['content_hash'],expected)
        self.assertEqual(self.c.accept(m),refs)
    def test_null_hash_is_treated_as_missing(self):
        task=self.task(); m=submit(self.c,task); expected=m['files'][0]['content_hash']; m['files'][0]['content_hash']=None
        self.assertEqual(self.c.accept(m)[0]['content_hash'],expected)
    def test_resending_an_accepted_submission_without_hash_is_harmless_after_rework(self):
        from workflow.runtime.flow import record_failure
        task=self.task(); m=submit(self.c,task); m['files'][0].pop('content_hash'); refs=self.c.accept(m)
        record_failure(self.c,task['task_id'],{'rule_id':'Q1','target_id':'CH01','root_cause_category':'missing','kind':'quality'})
        self.assertNotEqual(self.c.state['tasks'][task['task_id']]['attempt_id'],m['attempt_id'])
        self.assertEqual(self.c.accept(m),refs)
    def test_changed_file_without_hash_is_not_treated_as_a_duplicate(self):
        task=self.task(); m=submit(self.c,task); m['files'][0].pop('content_hash'); self.c.accept(m)
        path=self.root/task['submission_dir']/'draft.json'; path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValidationError,'submission id collision'): self.c.accept(m)
    def test_summary_source_hash_is_filled_from_the_same_submission(self):
        task=self.c.issue('WRITE-CH01','writer',['chapter_draft','handoff_summary'],details={'chapter_id':'CH01'})
        ids={a['artifact_type']:a['artifact_id'] for a in task['expected_artifacts']}
        m=submit(self.c,task,ids['chapter_draft']); draft_hash=m['files'][0].pop('content_hash')
        summary=dict(schema_version='1.0',chapter_id='CH01',source_ref={'artifact_id':ids['chapter_draft'],'version':1,'content_hash':None},basis='observed',summary_scope='own_chapter_only',
                     covered_topics=[],introduced_terms=[],constraints_and_caveats=[],open_loops=[],unverified_items=[],read_more_refs=[])
        (self.root/task['submission_dir']/'summary.json').write_bytes(canonical(summary))
        m['files'].insert(0,dict(artifact_id=ids['handoff_summary'],artifact_type='handoff_summary',relative_path='summary.json',media_type='application/json'))
        ref=next(r for r in self.c.accept(m) if r['artifact_id']==ids['handoff_summary'])
        self.assertEqual(self.c.read(ref)['source_ref']['content_hash'],draft_hash)
    def test_summary_without_hash_for_an_unsubmitted_draft_is_rejected(self):
        task=self.c.issue('WRITE-CH01','writer',['chapter_draft','handoff_summary'],details={'chapter_id':'CH01'})
        ids={a['artifact_type']:a['artifact_id'] for a in task['expected_artifacts']}
        m=submit(self.c,task,ids['chapter_draft'])
        summary=dict(schema_version='1.0',chapter_id='CH01',source_ref={'artifact_id':'CHAPTER-DRAFT-CH99','version':1},basis='observed',summary_scope='own_chapter_only',
                     covered_topics=[],introduced_terms=[],constraints_and_caveats=[],open_loops=[],unverified_items=[],read_more_refs=[])
        (self.root/task['submission_dir']/'summary.json').write_bytes(canonical(summary))
        m['files'].append(dict(artifact_id=ids['handoff_summary'],artifact_type='handoff_summary',relative_path='summary.json',media_type='application/json'))
        with self.assertRaisesRegex(ValidationError,'missing content_hash'): self.c.accept(m)
        self.assertEqual(self.c.state['artifacts'],{})
    def test_fact_checker_cannot_be_assigned_manuscript_writes(self):
        with self.assertRaises(ValidationError):self.c.issue('FACT-WRITE','fact-checker',['chapter_draft'])
    def test_uncommitted_artifact_is_orphan_not_accepted(self):
        p=self.root/'books'/self.c.state['brief']['book_id']/'artifacts'/'orphan.json'
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text('{}')
        state=Coordinator(self.root).recover()
        self.assertEqual(state['artifacts'],{})
        self.assertIn(p.relative_to(self.root).as_posix(),state['recovery_orphans'])
