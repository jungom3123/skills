import tempfile
import unittest
import os
import ctypes
from tests.support import brief
from tests.integration.test_storage import submit
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.context import build_packet
from workflow.runtime.contracts import canonical,digest
from workflow.runtime.flow import record_failure
from workflow.runtime.flow import next_work
from workflow.runtime.validation import ValidationError
from workflow.runtime.storage import safe_path

class ReviewRegressionTests(unittest.TestCase):
    def test_equivalence_reuse_tracks_subsequent_source_revision(self):
        from workflow.runtime.impact import apply_impact
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());ch01={'chapter_id':'CH01'};t=c.issue('ORIGINAL','writer',['chapter_draft'],details=ch01);old=c.accept(submit(c,t))[0]
            consumer=c.issue('CONSUMER','writer',['chapter_draft'],[old],details={'chapter_id':'CH02'});c.accept(submit(c,consumer))
            t=c.issue('REVISION','writer',['chapter_draft'],details=ch01);new=c.accept(submit(c,t))[0]
            apply_impact(c,old,new,'equivalent','Only a spelling correction; all conditions and anchors retained.')
            self.assertIn(new,c.state['artifacts']['CHAPTER-DRAFT-CH02@1']['input_refs'])
            self.assertEqual(c.state['artifacts']['CHAPTER-DRAFT-CH02@1']['impact_status'],'reviewed_no_change')
            t=c.issue('LATER','writer',['chapter_draft'],details=ch01);c.accept(submit(c,t))
            self.assertEqual(c.state['artifacts']['CHAPTER-DRAFT-CH02@1']['impact_status'],'needs_impact_review')

    def test_handoff_requires_fact_and_editor_qa_on_same_source(self):
        from workflow.runtime.quality import approve_handoff
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief()); t=c.issue('WRITE','writer',['chapter_draft','handoff_summary','claim_register'],details={'chapter_id':'CH01'})
            m=submit(c,t);draft_ref={'artifact_id':'CHAPTER-DRAFT-CH01','version':1,'content_hash':m['files'][0]['content_hash']}
            extra=[('HANDOFF-SUMMARY-CH01','handoff_summary',{'schema_version':'1.0','chapter_id':'CH01','source_ref':draft_ref,'basis':'observed','summary_scope':'own_chapter_only','covered_topics':[],'introduced_terms':[],'constraints_and_caveats':[],'open_loops':[],'unverified_items':[],'read_more_refs':[]}),('CLAIM-REGISTER-CH01','claim_register',{'schema_version':'1.0','claims':[]})]
            for aid,kind,payload in extra:
                raw=canonical(payload);name=aid+'.json';(c.root/t['submission_dir']/name).write_bytes(raw)
                m['files'].append({'artifact_id':aid,'artifact_type':kind,'relative_path':name,'content_hash':digest(raw),'media_type':'application/json'})
            refs=c.accept(m);handoff=refs[1]
            def qa(role,tid,rules,**extra):
                job=c.issue(tid,role,['qa_report'],refs)
                report=dict(schema_version='1.0',target_refs=refs[:2],verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='CH01-B01') for r in rules],coverage=['CH01-B01'],reviewer_task=tid,**extra)
                raw=canonical(report);(c.root/job['submission_dir']/'qa.json').write_bytes(raw)
                manifest=dict(submission_id='SUB-'+tid,book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=tid,attempt_id=job['attempt_id'],files=[dict(artifact_id=job['expected_artifacts'][0]['artifact_id'],artifact_type='qa_report',relative_path='qa.json',content_hash=digest(raw),media_type='application/json')])
                return c.accept(manifest)[0]
            editor=qa('editor','EDITOR',['summary_fidelity','unverified_preserved'])
            with self.assertRaises(ValidationError): approve_handoff(c,handoff,editor)
            qa('fact-checker','FACT',['claim_inventory','risk_sampling','source_alignment'],sampling_seed=7,selected_claim_ids=['AUDIT-CH01-B01'],claim_verdicts=[dict(claim_id='AUDIT-CH01-B01',status='not_applicable',reason='Clearly hypothetical')])
            approve_handoff(c,handoff,editor)
            self.assertTrue(c.state['artifacts']['HANDOFF-SUMMARY-CH01@1']['handoff_ready'])

    def test_live_submission_without_host_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); data=brief();data['execution_mode']='live';c.start(data)
            t=c.issue('WRITE','writer',['chapter_draft'])
            with self.assertRaises(ValidationError): c.accept(submit(c,t))

    @unittest.skipUnless(os.name=='nt','Windows short paths')
    def test_windows_short_alias_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=__import__('pathlib').Path(d)/'LongSubmissionName'/'LongArtifactName.json'
            p.parent.mkdir();p.write_text('{}')
            buf=ctypes.create_unicode_buffer(32768)
            if not ctypes.windll.kernel32.GetShortPathNameW(str(p),buf,len(buf)): self.skipTest('8.3 paths unavailable')
            short=__import__('pathlib').Path(buf.value)
            relative=short.parent.name+'/'+short.name
            if '~' not in relative:self.skipTest('8.3 aliases disabled')
            with self.assertRaises(ValidationError): safe_path(d,relative)

    def test_retry_refreshes_new_version_and_invalidates_old_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            first=c.issue('WRITE','writer',['chapter_draft']); old=c.accept(submit(c,first))[0]
            c.issue('EDIT','editor',['qa_report'],[old])
            revised=c.issue('WRITE-REVISION','writer',['chapter_draft']); new=c.accept(submit(c,revised))[0]
            record_failure(c,'EDIT',{'rule_id':'VERSION','target_id':'DRAFT-1','root_cause_category':'stale_input'})
            self.assertEqual(c.state['tasks']['EDIT']['input_refs'],[new])

    def test_updated_input_replans_existing_review_task(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            w=c.issue('WRITE','writer',['chapter_draft']);old=c.accept(submit(c,w))[0]
            editor=c.issue('EDIT','editor',['qa_report'],[old])
            revision=c.issue('REVISION','writer',['chapter_draft']);new=c.accept(submit(c,revision))[0]
            result=next_work(c)
            self.assertEqual(result['task_id'],'EDIT')
            self.assertNotEqual(result['attempt_id'],editor['attempt_id'])
            self.assertEqual(result['input_refs'],[new])

    def test_writer_revision_invalidates_review_and_preserves_artifact_identity(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());w=c.issue('WRITE','writer',['chapter_draft']);old=c.accept(submit(c,w))[0]
            editor=c.issue('EDIT','editor',['qa_report'],[old])
            payload={'schema_version':'1.0','target_refs':[old],'verdict':'pass','rules':[{'id':'content_integrity','severity':'critical','passed':True,'evidence':'B1'}],'coverage':['B1'],'reviewer_task':'EDIT'}
            raw=canonical(payload);(c.root/editor['submission_dir']/'qa.json').write_bytes(raw)
            c.accept(dict(submission_id='SUB-EDIT',book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id='EDIT',attempt_id=editor['attempt_id'],files=[dict(artifact_id=editor['expected_artifacts'][0]['artifact_id'],artifact_type='qa_report',relative_path='qa.json',content_hash=digest(raw),media_type='application/json')]))
            record_failure(c,'WRITE',dict(rule_id='CONTENT',target_id='DRAFT-1',root_cause_category='clarity'))
            self.assertNotEqual(c.state['artifacts']['QA-REPORT-BOOK-EDITOR@1']['impact_status'],'clean')
            retried=c.state['tasks']['WRITE']
            with self.assertRaises(ValidationError):c.accept(submit(c,retried,'DIFFERENT-DRAFT'))
            new=c.accept(submit(c,retried))[0]
            work=next_work(c)
            self.assertEqual(work['task_id'],'EDIT');self.assertEqual(work['input_refs'],[new])

    def test_editor_can_receive_unapproved_handoff_for_review(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief()); t=c.issue('WRITE','writer',['chapter_draft','handoff_summary'],details={'chapter_id':'CH01'})
            m=submit(c,t);draft_ref={'artifact_id':'CHAPTER-DRAFT-CH01','version':1,'content_hash':m['files'][0]['content_hash']}
            payload={'schema_version':'1.0','chapter_id':'CH01','source_ref':draft_ref,'basis':'observed','summary_scope':'own_chapter_only',
                     'covered_topics':[],'introduced_terms':[],'constraints_and_caveats':[],'open_loops':[],'unverified_items':[],'read_more_refs':[]}
            raw=canonical(payload); (c.root/t['submission_dir']/'summary.json').write_bytes(raw)
            m['files'].append({'artifact_id':'HANDOFF-SUMMARY-CH01','artifact_type':'handoff_summary','relative_path':'summary.json','content_hash':digest(raw),'media_type':'application/json'})
            refs=c.accept(m); editor=c.issue('EDIT','editor',['qa_report'],refs)
            packet=build_packet(c,editor,'Review summary fidelity')
            self.assertTrue(any(p['kind']=='handoff_summary' for p in packet['input_locations']))
            self.assertEqual(packet['selected_handoffs'],[])
            summary=c.state['artifacts']['HANDOFF-SUMMARY-CH01@1']
            self.assertIn(draft_ref,summary['input_refs'])
