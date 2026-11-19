import tempfile
import unittest
from tests.support import brief, ROOT
from workflow.runtime.coordinator import Coordinator
from workflow.runtime.flow import next_work, advance_phase, record_failure
from workflow.runtime.validation import ValidationError
from workflow.runtime.contracts import canonical,digest

class FlowTests(unittest.TestCase):
    def test_writer_can_request_missing_context_without_fabricating_draft(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE','writer',['chapter_draft'])
            payload=dict(schema_version='1.0',requester_task='WRITE',missing_information='source wording',why_needed='avoid inventing a quotation',requested_refs_or_topics=['exact quote'],blocking=True,max_scope='one paragraph',known_versions=[])
            raw=canonical(payload);(c.root/t['submission_dir']/'request.json').write_bytes(raw)
            refs=c.accept(dict(submission_id='REQUEST-1',book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id='WRITE',attempt_id=t['attempt_id'],files=[dict(artifact_id='CONTEXT-REQUEST-WRITE-001',artifact_type='context_request',relative_path='request.json',content_hash=digest(raw),media_type='application/json')]))
            self.assertEqual(c.state['tasks']['WRITE']['status'],'blocked')
            self.assertEqual(c.state['tasks']['WRITE']['request_refs'],refs)
            self.assertNotIn('output_refs',c.state['tasks']['WRITE'])
    def test_initial_work_is_persona_design_and_phase_cannot_skip(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief())
            work=next_work(c)
            self.assertEqual(work['role'],'interview')
            self.assertEqual(work['details']['mode'],'persona_design')
            self.assertEqual(work['output_types'],['persona_set'])
            with self.assertRaises(ValidationError): advance_phase(c)
    def test_quality_retries_get_new_attempt_then_block(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d); c.start(brief()); t=c.issue('WRITE','writer',['chapter_draft'])
            failure={'rule_id':'Q1','target_id':'CH1','root_cause_category':'missing'}
            result=record_failure(c,'WRITE',failure)
            self.assertEqual(result['action'],'revise')
            self.assertNotEqual(c.state['tasks']['WRITE']['attempt_id'],t['attempt_id'])
            record_failure(c,'WRITE',failure)
            result=record_failure(c,'WRITE',failure)
            self.assertEqual(result['action'],'blocked')
            self.assertEqual(c.state['status'],'blocked')

class NamingFlowTests(unittest.TestCase):
    def _manifest(self,c,t,files):
        return dict(submission_id='SUB-'+t['attempt_id'],book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=t['task_id'],attempt_id=t['attempt_id'],files=files)
    def _file(self,c,t,artifact_id,kind,payload):
        raw=canonical(payload);name=artifact_id+'.json';(c.root/t['submission_dir']/name).write_bytes(raw)
        return dict(artifact_id=artifact_id,artifact_type=kind,relative_path=name,content_hash=digest(raw),media_type='application/json')
    def test_manifest_must_use_assigned_artifact_ids(self):
        from workflow.runtime.context import build_packet
        draft={'schema_version':'1.0','chapter_id':'CH01','blocks':[{'id':'CH01-B01','text':'가상 예시입니다.','content_type':'hypothetical_example'}]}
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01'})
            self.assertEqual(t['expected_artifacts'],[{'artifact_id':'CHAPTER-DRAFT-CH01','artifact_type':'chapter_draft'}])
            packet=build_packet(c,t,'rules')
            self.assertEqual(packet['output_targets'][0]['artifact_id'],'CHAPTER-DRAFT-CH01')
            self.assertEqual(packet['output_targets'][0]['next_version'],1)
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'DRAFT-1','chapter_draft',draft)]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'CHAPTER-DRAFT-CH01','chapter_draft',draft)]))
            self.assertEqual(refs[0]['artifact_id'],'CHAPTER-DRAFT-CH01')
            self.assertIn('/artifacts/CHAPTER-DRAFT-CH01/v1/',c.state['artifacts']['CHAPTER-DRAFT-CH01@1']['relative_path'])
    def test_request_ids_follow_task_pattern(self):
        payload=dict(schema_version='1.0',requester_task='WRITE-CH01',missing_information='x',why_needed='y',requested_refs_or_topics=['z'],blocking=True,max_scope='one paragraph',known_versions=[])
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01'})
            packet=__import__('workflow.runtime.context',fromlist=['build_packet']).build_packet(c,t,'rules')
            self.assertEqual(packet['output_patterns'],{'context_request':'CONTEXT-REQUEST-WRITE-CH01-','change_request':'CHANGE-REQUEST-WRITE-CH01-'})
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'CONTEXT-1','context_request',payload)]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'CONTEXT-REQUEST-WRITE-CH01-001','context_request',payload)]))
            self.assertEqual(c.state['tasks']['WRITE-CH01']['request_refs'],refs)
    def test_research_assets_are_sequential_and_revisions_can_add(self):
        asset=lambda n:asset_payload(n)
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('RESEARCH-CH02','research',['research_asset'],details={'chapter_id':'CH02'})
            self.assertEqual(t['expected_artifacts'],[])
            self.assertEqual(c.state['tasks']['RESEARCH-CH02']['output_patterns'],{'research_asset':'RESEARCH-ASSET-CH02-','context_request':'CONTEXT-REQUEST-RESEARCH-CH02-','change_request':'CHANGE-REQUEST-RESEARCH-CH02-'})
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'SOURCES-CH02','research_asset',asset('SOURCES-CH02'))]))
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-002','research_asset',asset('RESEARCH-ASSET-CH02-002'))]))
            c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-001','research_asset',asset('RESEARCH-ASSET-CH02-001')),self._file(c,t,'RESEARCH-ASSET-CH02-002','research_asset',asset('RESEARCH-ASSET-CH02-002'))]))
            record_failure(c,'RESEARCH-CH02',{'rule_id':'R','target_id':'RESEARCH-ASSET-CH02-001','root_cause_category':'missing'})
            t=c.state['tasks']['RESEARCH-CH02']
            with self.assertRaises(ValidationError): c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-001','research_asset',dict(asset('RESEARCH-ASSET-CH02-001'),title='revised'))]))
            refs=c.accept(self._manifest(c,t,[self._file(c,t,'RESEARCH-ASSET-CH02-00'+str(i),'research_asset',dict(asset('RESEARCH-ASSET-CH02-00'+str(i)),title='v'+str(i))) for i in (1,2,3)]))
            self.assertEqual([r['version'] for r in refs],[2,2,1])

class ArchitectureFlowTests(unittest.TestCase):
    def _submit(self,c,t,payloads):
        files=[]
        for kind,payload in payloads:
            aid=next(a['artifact_id'] for a in t['expected_artifacts'] if a['artifact_type']==kind) if kind!='research_asset' else payload['asset_id']
            raw=canonical(payload);name=aid+'.json';(c.root/t['submission_dir']/name).write_bytes(raw)
            files.append(dict(artifact_id=aid,artifact_type=kind,relative_path=name,content_hash=digest(raw),media_type='application/json'))
        return c.accept(dict(submission_id='SUB-'+t['attempt_id'],book_id=c.state['brief']['book_id'],run_id=c.state['run_id'],task_id=t['task_id'],attempt_id=t['attempt_id'],files=files))
    def test_outline_is_designed_in_four_steps_and_gated_by_outline_qa(self):
        from tests.support import bible_payload, blueprint_payload
        from workflow.runtime.quality import OUTLINE_RULES
        from workflow.runtime.dispatch import prepare_dispatch,record_spawn,record_terminal
        def take(c):
            work=next_work(c);prepare_dispatch(c,work['task_id'],8)
            record_spawn(c,work['task_id'],'SIM-'+work['task_id']);record_terminal(c,'SIM-'+work['task_id'],'completed','simulation only')
            return work
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            with c.transaction('fixture'): c.state['phase']='architecture'
            t=take(c);self.assertEqual((t['task_id'],t['role'],t['output_types']),('BOOK-BIBLE','architect',['book_bible']))
            self.assertEqual(next_work(c)['operation'],'advance_or_wait')
            self._submit(c,t,[('book_bible',bible_payload())])
            first=take(c);second=take(c)
            self.assertEqual({first['task_id'],second['task_id']},{'BLUEPRINT-CH01','BLUEPRINT-CH02'})
            self.assertEqual(first['details']['chapter_id'],'CH01');self.assertEqual(first['details']['task']['outline']['chapter_id'],'CH01')
            self.assertEqual(next_work(c)['operation'],'advance_or_wait')
            for t in (first,second): self._submit(c,t,[('chapter_blueprint',blueprint_payload(t['details']['chapter_id']))])
            t=take(c);self.assertEqual(t['task_id'],'DEPENDENCY-PLAN')
            self.assertEqual(len([r for r in t['input_refs'] if r['artifact_id'].startswith('CHAPTER-BLUEPRINT')]),2)
            self._submit(c,t,[('dependency_plan',dict(schema_version='1.0',chapters=[dict(chapter_id='CH01',requires_actual=[],context_links=[]),dict(chapter_id='CH02',requires_actual=['CH01'],context_links=[])]))])
            t=take(c);self.assertEqual((t['task_id'],t['role']),('QA-OUTLINE','editor'))
            self.assertEqual(t['expected_artifacts'][0]['artifact_id'],'QA-REPORT-BOOK-OUTLINE')
            self.assertEqual(set(t['details']['task']['required_rules']),OUTLINE_RULES)
            with self.assertRaises(ValidationError): advance_phase(c)
            report=dict(schema_version='1.0',target_refs=t['input_refs'],verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='fixture') for r in sorted(OUTLINE_RULES)],coverage=[],reviewer_task='QA-OUTLINE')
            self._submit(c,t,[('qa_report',report)])
            self.assertEqual(advance_phase(c),'research')
            tasks={take(c)['task_id'],take(c)['task_id']}
            self.assertEqual(tasks,{'RESEARCH-CH01','RESEARCH-CH02'})
            with self.assertRaises(ValidationError): advance_phase(c)
            for tid in ('RESEARCH-CH01','RESEARCH-CH02'): self._submit(c,c.state['tasks'][tid],[('research_asset',asset_payload(c.state['tasks'][tid]['output_patterns']['research_asset']+'001'))])
            self.assertEqual(sorted(c.state['latest']),sorted(['BOOK-BIBLE','CHAPTER-BLUEPRINT-CH01','CHAPTER-BLUEPRINT-CH02','DEPENDENCY-PLAN','QA-REPORT-BOOK-OUTLINE','RESEARCH-ASSET-CH01-001','RESEARCH-ASSET-CH02-001']))
            self.assertEqual(advance_phase(c),'writing')
            write=take(c);self.assertEqual(write['task_id'],'WRITE-CH01')
            self.assertEqual([r['artifact_id'] for r in write['input_refs'] if r['artifact_id'].startswith('RESEARCH')],['RESEARCH-ASSET-CH01-001'])
            self.assertEqual(write['details']['task']['blueprint'],'CHAPTER-BLUEPRINT-CH01')
            self.assertIn('CHAPTER-BLUEPRINT-CH01',[r['artifact_id'] for r in write['input_refs']])
            draft=dict(schema_version='1.0',chapter_id='CH01',blocks=[{'id':'CH01-H1','text':'절 하나','content_type':'author_view','heading_level':2},{'id':'CH01-H2','text':'절 둘','content_type':'author_view','heading_level':2},{'id':'CH01-B1','text':'가상 예시.','content_type':'hypothetical_example'}])
            summary=dict(schema_version='1.0',chapter_id='CH01',source_ref=dict(artifact_id='CHAPTER-DRAFT-CH01',version=1,content_hash=digest(canonical(draft))),basis='observed',summary_scope='own_chapter_only',covered_topics=[],introduced_terms=[],constraints_and_caveats=[],open_loops=[],unverified_items=[],read_more_refs=[])
            self._submit(c,write,[('chapter_draft',draft),('handoff_summary',summary),('claim_register',dict(schema_version='1.0',claims=[]))])
            from workflow.runtime.quality import editorial_requirements
            reviews={take(c)['task_id']:None for _ in range(2)}
            self.assertEqual(set(reviews),{'QA-editor-CH01','QA-fact-checker-CH01'})
            editor=c.state['tasks']['QA-editor-CH01']
            self.assertEqual(editor['expected_artifacts'][0]['artifact_id'],'QA-REPORT-CH01-EDITOR')
            self.assertTrue(editorial_requirements('practical','chapter')[0]|{'summary_fidelity','unverified_preserved'}<=set(editor['details']['task']['required_rules']))
    def test_draft_must_follow_blueprint_sections(self):
        from tests.support import blueprint_payload
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            t=c.issue('WRITE-CH01','writer',['chapter_draft'],details={'chapter_id':'CH01','task':blueprint_payload('CH01')})
            body={'id':'CH01-B01','text':'본문','content_type':'author_view'}
            with self.assertRaises(ValidationError): self._submit(c,t,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=[body]))])
            heading=lambda n,s:{'id':f'CH01-H{n}','text':s,'content_type':'author_view','heading_level':2}
            self._submit(c,t,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=[heading(1,'절 하나'),body,heading(2,'절 둘')]))])

def asset_payload(asset_id):
    return dict(schema_version='1.0',asset_id=asset_id,title='disposition',source_type='user_input',source_url_or_path='fixture',author_or_publisher=None,published_at=None,updated_at=None,retrieved_at='2026-10-21T00:00:00+09:00',access_status='unavailable',evidence_locators=[],supported_claims=[],limitations=['none'],usage_rights='test',conflicting_sources=[],snapshot_ref=None,content_hash=None)

class ReviewFixTests(unittest.TestCase):
    """Regressions from the whole-branch review."""
    def _submit(self,c,t,payloads):
        return ArchitectureFlowTests._submit(self,c,t,payloads)
    def _take(self,c):
        from workflow.runtime.dispatch import prepare_dispatch,record_spawn,record_terminal
        work=next_work(c);prepare_dispatch(c,work['task_id'],8)
        record_spawn(c,work['task_id'],'SIM-'+work['task_id']+work['attempt_id']);record_terminal(c,'SIM-'+work['task_id']+work['attempt_id'],'completed','simulation only')
        return work
    def _design(self,c,chapters=('CH01','CH02'),blueprint=None):
        from tests.support import bible_payload, blueprint_payload
        from workflow.runtime.quality import OUTLINE_RULES
        blueprint=blueprint or blueprint_payload
        with c.transaction('fixture'): c.state['phase']='architecture'
        self._submit(c,self._take(c),[('book_bible',bible_payload(chapters))])
        for _ in chapters:
            t=self._take(c);self._submit(c,t,[('chapter_blueprint',blueprint(t['details']['chapter_id']))])
        self._submit(c,self._take(c),[('dependency_plan',dict(schema_version='1.0',chapters=[dict(chapter_id=cid,requires_actual=[],context_links=[]) for cid in chapters]))])
        t=self._take(c)
        self._submit(c,t,[('qa_report',dict(schema_version='1.0',target_refs=t['input_refs'],verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='fixture') for r in sorted(OUTLINE_RULES)],coverage=[],reviewer_task=t['task_id']))])
        return t
    def test_writer_packet_fits_budget_with_realistic_korean_blueprint(self):
        from tests.support import realistic_blueprint
        from workflow.runtime.context import build_packet
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());self._design(c,blueprint=realistic_blueprint)
            advance_phase(c)
            for _ in range(2):
                t=self._take(c);self._submit(c,t,[('research_asset',asset_payload(t['output_patterns']['research_asset']+'001'))])
            advance_phase(c);write=next_work(c)
            self.assertEqual(write['task_id'],'WRITE-CH01')
            self.assertNotIn('sections',write['details']['task'])
            packet=build_packet(c,write,(ROOT/'plugins/ebook-workflow/workflow/roles/common.md').read_text(encoding='utf-8')+(ROOT/'plugins/ebook-workflow/workflow/roles/writer.md').read_text(encoding='utf-8'))
            self.assertTrue(any(l['kind']=='chapter_blueprint' for l in packet['input_locations']))
            self.assertLessEqual(packet['token_budget']['budgeted_tokens'],8000)
    def test_research_asset_id_must_equal_its_artifact_id(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('RESEARCH-CH01','research',['research_asset'],details={'chapter_id':'CH01'})
            with self.assertRaises(ValidationError): self._submit(c,t,[('research_asset',asset_payload('SOURCE'))])
            self._submit(c,t,[('research_asset',asset_payload('RESEARCH-ASSET-CH01-001'))])
    def test_chapter_payload_must_match_assigned_scope(self):
        from tests.support import blueprint_payload
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            t=c.issue('BLUEPRINT-CH02','architect',['chapter_blueprint'],details={'chapter_id':'CH02'})
            with self.assertRaises(ValidationError): self._submit(c,t,[('chapter_blueprint',blueprint_payload('CH01'))])
            t=c.issue('WRITE-CH02','writer',['chapter_draft'],details={'chapter_id':'CH02'})
            with self.assertRaises(ValidationError): self._submit(c,t,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=[{'id':'B1','text':'x','content_type':'author_view'}]))])
    def test_draft_structure_follows_the_current_blueprint_after_revision(self):
        from tests.support import blueprint_payload
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief())
            bp=c.issue('BLUEPRINT-CH01','architect',['chapter_blueprint'],details={'chapter_id':'CH01'})
            v1=self._submit(c,bp,[('chapter_blueprint',blueprint_payload('CH01'))])
            write=c.issue('WRITE-CH01','writer',['chapter_draft'],v1,details={'chapter_id':'CH01'})
            record_failure(c,'BLUEPRINT-CH01',{'rule_id':'OUTLINE','target_id':'CH01','root_cause_category':'design'})
            revised=blueprint_payload('CH01');revised['sections'][1]['title']='고친 절'
            self._submit(c,c.state['tasks']['BLUEPRINT-CH01'],[('chapter_blueprint',revised)])
            write=next_work(c);self.assertEqual(write['task_id'],'WRITE-CH01');self.assertEqual(write['input_refs'][0]['version'],2)
            heading=lambda n,s:{'id':f'CH01-H{n}','text':s,'content_type':'author_view','heading_level':2}
            old=[heading(1,'절 하나'),heading(2,'절 둘')];new=[heading(1,'절 하나'),heading(2,'고친 절')]
            with self.assertRaises(ValidationError): self._submit(c,write,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=old))])
            self._submit(c,write,[('chapter_draft',dict(schema_version='1.0',chapter_id='CH01',blocks=new))])
    def test_bible_revision_adds_and_removes_chapters_without_dead_ends(self):
        from tests.support import bible_payload, blueprint_payload
        from workflow.runtime.quality import OUTLINE_RULES
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());self._design(c)
            record_failure(c,'BOOK-BIBLE',{'rule_id':'OUTLINE','target_id':'BOOK','root_cause_category':'design'})
            self._submit(c,c.state['tasks']['BOOK-BIBLE'],[('book_bible',bible_payload(('CH01','CH03')))])
            seen=set()
            for _ in range(6):
                work=next_work(c)
                if work.get('operation'):break
                seen.add(work['task_id'])
                if work['task_id']=='BLUEPRINT-CH03':self._submit(c,self._take(c),[('chapter_blueprint',blueprint_payload('CH03'))]);continue
                if work['task_id']=='BLUEPRINT-CH01':self._submit(c,self._take(c),[('chapter_blueprint',blueprint_payload('CH01'))]);continue
                if work['task_id']=='DEPENDENCY-PLAN':self._submit(c,self._take(c),[('dependency_plan',dict(schema_version='1.0',chapters=[dict(chapter_id=cid,requires_actual=[],context_links=[]) for cid in ('CH01','CH03')]))]);continue
                if work['task_id']=='QA-OUTLINE':
                    t=self._take(c);ids={r['artifact_id'] for r in t['input_refs']}
                    self.assertIn('CHAPTER-BLUEPRINT-CH03',ids);self.assertNotIn('CHAPTER-BLUEPRINT-CH02',ids)
                    self._submit(c,t,[('qa_report',dict(schema_version='1.0',target_refs=t['input_refs'],verdict='pass',rules=[dict(id=r,severity='critical',passed=True,evidence='fixture') for r in sorted(OUTLINE_RULES)],coverage=[],reviewer_task='QA-OUTLINE'))]);continue
                self.fail('unexpected task '+work['task_id'])
            self.assertIn('BLUEPRINT-CH03',seen);self.assertNotIn('BLUEPRINT-CH02',seen)
            self.assertEqual(c.state['tasks']['BLUEPRINT-CH02']['status'],'retired')
            self.assertEqual(advance_phase(c),'research')
    def test_retry_packet_tells_the_agent_which_variable_ids_to_keep(self):
        from workflow.runtime.context import build_packet
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(d);c.start(brief());t=c.issue('RESEARCH-CH02','research',['research_asset'],details={'chapter_id':'CH02'})
            self.assertEqual(build_packet(c,t,'rules')['output_reservations']['research_asset'],{'prefix':'RESEARCH-ASSET-CH02-','must_include':[],'next_number':1})
            self._submit(c,t,[('research_asset',asset_payload('RESEARCH-ASSET-CH02-00'+str(i))) for i in (1,2)])
            record_failure(c,'RESEARCH-CH02',{'rule_id':'R','target_id':'RESEARCH-ASSET-CH02-001','root_cause_category':'missing'})
            packet=build_packet(c,c.state['tasks']['RESEARCH-CH02'],'rules')
            self.assertEqual(packet['output_reservations']['research_asset'],{'prefix':'RESEARCH-ASSET-CH02-','must_include':['RESEARCH-ASSET-CH02-001','RESEARCH-ASSET-CH02-002'],'next_number':3})
            self.assertEqual(packet['output_reservations']['context_request']['next_number'],1)
