"""Only official registrar. A host Orchestrator drives the explicit operations."""
import copy
import json
from contextlib import contextmanager
from pathlib import Path
from .brief import normalize_brief
from .contracts import artifact_ref, canonical, digest, now, ref_key, uid, ROLES
from .storage import ProjectLock, safe_path, atomic_write, replay, commit
from .validation import require, identifier, validate_ref, validate_submission, validate_payload

class Coordinator:
    def __init__(self, root):
        self.root=Path(root).absolute()
        require(not self.root.is_symlink(),'project root may not be symlink')
        if self.root.exists():require(not(getattr(self.root.lstat(),'st_file_attributes',0)&0x400),'project root may not be reparse point')
        self.root=self.root.resolve(); self.state={}

    def _load(self):
        self.state,previous,sequence=replay(self.root)
        if self.state and 'policy_snapshot' not in self.state:
            # Early v1 journals used these fixed PRD defaults, before snapshots
            # were persisted. Preserve the run and record the compatibility step.
            from .policy import baseline
            policy=baseline()
            policy['policy_id']='POLICY-BASELINE-1.0'
            policy['concurrency']['max_active_subagents']=4
            policy['concurrency'].pop('max_active_writers',None)
            resources=policy['resources']
            require(resources['max_root_dispatched_task_attempts']==200 and resources['max_research_search_requests']==120 and resources['max_automatic_run_seconds']==14400,'legacy policy cannot be inferred from changed defaults')
            self.state['policy_snapshot']=policy;self.state['policy_hash']=digest(canonical(policy))
            self.state['decisions'].append({'migration':'legacy_v1_policy_snapshot','reason':'adopt unchanged fixed v1 PRD defaults; preserve completed work','at':now()})
        for source in self.state.get('materials',[]):
            path=safe_path(self.root,source['relative_path'])
            require(path.is_file() and digest(path.read_bytes())==source['content_hash'],'source material changed')
        for artifact in self.state.get('artifacts',{}).values():
            path=safe_path(self.root,artifact['relative_path'])
            require(path.is_file() and digest(path.read_bytes())==artifact['content_hash'],
                    f"integrity violation: {artifact['artifact_id']}; quarantine and investigate")
        return previous,sequence

    @contextmanager
    def transaction(self,reason):
        with ProjectLock(self.root):
            previous,sequence=self._load(); before=copy.deepcopy(self.state)
            try:
                yield self.state
                self.state['updated_at']=now()
                commit(self.root,self.state,reason,previous,sequence)
            except BaseException:
                self.state=before
                raise

    def recover(self):
        with ProjectLock(self.root):
            self._load()
            if self.state:
                known={a['relative_path'] for a in self.state['artifacts'].values()}
                base=safe_path(self.root,f"books/{self.state['brief']['book_id']}/artifacts")
                orphans=[p.relative_to(self.root).as_posix() for p in base.rglob('*') if p.is_file() and p.relative_to(self.root).as_posix() not in known] if base.exists() else []
                result=copy.deepcopy(self.state); result['recovery_orphans']=orphans
                atomic_write(safe_path(self.root,'.workflow/state.json'),canonical(self.state))
                return result
            return {}

    def start(self,data):
        brief=normalize_brief(data)
        from .policy import baseline
        policy=baseline()
        with self.transaction('start'):
            require(not self.state or self.state['status'] in ('completed','cancelled'),'active project run exists')
            require(not safe_path(self.root,f"books/{brief['book_id']}").exists(),'book id already used')
            self.state={'schema_version':'1.0','run_id':uid('RUN'),'brief':brief,'status':'running','phase':'persona_design',
                        'policy_snapshot':policy,'policy_hash':digest(canonical(policy)),
                        'created_at':now(),'tasks':{},'artifacts':{},'latest':{},'submissions':{},'decisions':[],
                        'usage':{'attempts':0,'searches':0,'seconds':0},'release':None}
            from .materials import import_materials
            self.state['materials']=import_materials(self.root,brief['book_id'],data.get('materials',[]))
            brief['author_perspective_refs']=[m['material_id'] for m in self.state['materials'] if m['purpose']=='author_perspective']
            atomic_write(safe_path(self.root,f"books/{brief['book_id']}/brief/brief.json"),canonical(brief))
        return copy.deepcopy(self.state)

    def check_ref(self,ref,allow_stale=False):
        validate_ref(ref); a=self.state['artifacts'].get(ref_key(ref))
        require(a is not None and a['content_hash']==ref['content_hash'],'unresolved artifact ref')
        if not allow_stale:
            require(a['validity_status']=='accepted' and a['impact_status'] in ('clean','reviewed_no_change'),'stale or pending impact')
            require(self.state['latest'].get(a['artifact_id'])==ref_key(ref),'superseded input')
        return a

    def read(self,ref):
        a=self.check_ref(ref)
        return json.loads(safe_path(self.root,a['relative_path']).read_bytes())

    def issue(self,task_id,role,output_types,input_refs=None,details=None):
        identifier(task_id); require(role in ROLES,'unknown role')
        from .contracts import KINDS,ROLE_OUTPUTS
        require(isinstance(output_types,list) and output_types and set(output_types)<=KINDS,'invalid output contract')
        require(set(output_types)<=ROLE_OUTPUTS[role]|{'context_request','change_request'},'role cannot produce requested artifacts')
        with self.transaction('issue'):
            require(self.state.get('status')=='running','run not running')
            require(task_id not in self.state['tasks'],'task already exists')
            for ref in input_refs or []: self.check_ref(ref)
            attempt=uid('ATTEMPT')
            directory=f"books/{self.state['brief']['book_id']}/submissions/{self.state['run_id']}/{task_id}/{attempt}"
            safe_path(self.root,directory).mkdir(parents=True)
            task=dict(task_id=task_id,role=role,attempt_id=attempt,status='running',output_types=output_types,
                      input_refs=input_refs or [],submission_dir=directory,details=details or {},agent_id=None,
                      role_version='1.0',policy_version=self.state['policy_snapshot'].get('policy_id','1.0'),skill_version='1.0' if role in ('interview','research') else None)
            from .naming import expected_outputs,variable_prefix,VARIABLE_KINDS
            task['expected_artifacts']=expected_outputs(task)
            task['output_patterns']={kind:variable_prefix(kind,task) for kind in sorted((set(output_types)|{'context_request','change_request'})&VARIABLE_KINDS)}
            self.state['tasks'][task_id]=task
        return copy.deepcopy(task)

    def cancel(self,task_id):
        with self.transaction('cancel task'):
            task=self.state['tasks'][task_id]; task['status']='cancelled'
            task['cancel_requested']=True

    def _fill_hashes(self,manifest):
        """Workers have no hashing tool, so hash the files they list without a content_hash."""
        task=self.state['tasks'].get(manifest['task_id']); require(task,'unknown task')
        # A resend of an earlier attempt must hash that attempt's own files, so it stays a harmless duplicate.
        attempt=next((a for a in task.get('attempt_history',[]) if a['attempt_id']==manifest['attempt_id']),task)
        manifest=copy.deepcopy(manifest)
        for item in manifest['files']:
            if item.get('content_hash') is not None: continue
            path=safe_path(self.root,attempt['submission_dir']+'/'+item['relative_path'])
            require(path.is_file(),'missing submission file')
            item['content_hash']=digest(path.read_bytes())
        return manifest

    def accept(self,manifest):
        validate_submission(manifest)
        with self.transaction('accept submission'):
            manifest=self._fill_hashes(manifest)
            existing=self.state['submissions'].get(manifest['submission_id'])
            if existing:
                require(existing['manifest_hash']==digest(canonical(manifest)),'submission id collision')
                return existing['refs']
            require(manifest['book_id']==self.state['brief']['book_id'] and manifest['run_id']==self.state['run_id'],'wrong run')
            task=self.state['tasks'].get(manifest['task_id'])
            require(task and task['status'] in ('running','submitted') and task['attempt_id']==manifest['attempt_id'],'inactive or old attempt')
            if self.state['brief'].get('execution_mode','live')=='live':
                require(task.get('agent_id') and task.get('dispatch_state')=='terminal' and task.get('host_status')=='completed','live submission requires completed host execution evidence')
                packet_raw=safe_path(self.root,task['packet_path']).read_bytes()
                require(digest(packet_raw)==task['packet_hash'],'dispatch packet changed')
                packet=json.loads(packet_raw)
                require(packet['input_snapshot']==task['input_refs'] and digest(packet['instructions'].encode())==packet['instruction_hash'],'dispatch input or role mismatch')
            for ref in task['input_refs']: self.check_ref(ref)
            request_types={'context_request','change_request'}
            actual_types={f['artifact_type'] for f in manifest['files']}
            requests_only=actual_types<=request_types
            require(requests_only or actual_types-request_types==set(task['output_types']),'output contract mismatch')
            from .naming import VARIABLE_KINDS,variable_prefix,check_variable_ids
            if not requests_only:
                expected={(a['artifact_id'],a['artifact_type']) for a in task.get('expected_artifacts',[])}
                require({(a['artifact_id'],a['artifact_type']) for a in manifest['files'] if a['artifact_type'] not in VARIABLE_KINDS}==expected,'artifact ids must match the assigned output targets')
            for kind in actual_types&VARIABLE_KINDS:
                prefix=variable_prefix(kind,task)
                registered={aid for aid in self.state['latest'] if aid.startswith(prefix)}
                own={a['artifact_id'] for a in self.state['artifacts'].values() if a['task_id']==task['task_id'] and a['artifact_type']==kind} if kind=='research_asset' else set()
                check_variable_ids(prefix,[f['artifact_id'] for f in manifest['files'] if f['artifact_type']==kind],own,registered)
            prepared=[]
            for item in manifest['files']:
                path=safe_path(self.root,task['submission_dir']+'/'+item['relative_path'])
                require(path.is_file(),'missing submission file')
                raw=path.read_bytes(); require(digest(raw)==item['content_hash'],'submitted hash mismatch')
                require(item['media_type']=='application/json','v1 payloads must use JSON with stable block IDs')
                kind=item['artifact_type']; payload=json.loads(raw)
                source=payload.get('source_ref') if kind=='handoff_summary' and isinstance(payload,dict) else None
                if isinstance(source,dict) and source.get('content_hash') is None:
                    draft=next((f for f in manifest['files'] if f['artifact_id']==source.get('artifact_id')),None)
                    if draft: source['content_hash']=draft['content_hash']; raw=canonical(payload)
                payload=validate_payload(kind,payload)
                if kind in ('chapter_draft','integrated_manuscript'):
                    from .materials import validate_author_attribution
                    from .quality import lint_prose
                    validate_author_attribution(payload['blocks'],self.state.get('materials',[]));lint_prose(payload['blocks'])
                if kind=='persona_set':
                    people=payload['personas']; require(isinstance(people,list) and len(people)==10,'exactly ten personas required')
                    require(len({identifier(p['persona_id']) for p in people})==10,'persona ids must be unique')
                if kind=='interview_record':
                    from .interview import validate_interview
                    validate_interview(payload,task['details'].get('task',{}).get('persona',{}))
                if kind=='research_asset':
                    from .research import validate_research_asset
                    validate_research_asset(payload)
                    require(payload['asset_id']==item['artifact_id'],'research asset_id must equal its assigned artifact id')
                from .naming import scope_of
                scope=scope_of(task)
                if scope.startswith('CH'):
                    if kind in ('chapter_blueprint','chapter_draft','handoff_summary'):require(payload['chapter_id']==scope,'payload chapter outside the assigned scope')
                    if kind=='claim_register':require(all(claim['chapter_id']==scope for claim in payload['claims']),'claim chapter outside the assigned scope')
                if kind=='qa_report':
                    require(task['role'] in ('editor','fact-checker','integrator','publisher'),'QA role required')
                    require(payload['reviewer_task']==task['task_id'],'wrong reviewer identity')
                    require(payload['target_refs'] and all(r in task['input_refs'] for r in payload['target_refs']),'QA target outside task inputs')
                if kind=='dependency_plan':
                    from .scheduler import validate_graph
                    validate_graph(payload['chapters'])
                if kind in ('book_bible','chapter_blueprint'):
                    from .quality import check_design_payload
                    check_design_payload(kind,payload)
                if kind=='chapter_draft':
                    from .quality import check_draft_structure
                    blueprints=[self.read(r) for r in task['input_refs'] if self.state['artifacts'][ref_key(r)]['artifact_type']=='chapter_blueprint']
                    check_draft_structure(payload['blocks'],blueprints[0]['sections'] if blueprints else task['details'].get('task',{}).get('sections'))
                if kind=='interview_synthesis':
                    expected=[r for r in task['input_refs'] if self.check_ref(r)['artifact_type']=='interview_record']
                    require(len(payload['interview_refs'])==10 and {ref_key(r) for r in payload['interview_refs']}=={ref_key(r) for r in expected},'synthesis must cite exactly the ten assigned records')
                    for ref in payload['interview_refs']:self.check_ref(ref)
                oldkey=self.state['latest'].get(item['artifact_id']); old=self.state['artifacts'].get(oldkey)
                if old: require(old['producer_role']==task['role'] and old['artifact_type']==item['artifact_type'],'artifact ownership/type conflict')
                else: require(item['artifact_id'].casefold() not in {k.casefold() for k in self.state['latest']},'artifact id alias')
                version=old['version']+1 if old else 1
                destination=f"books/{manifest['book_id']}/artifacts/{item['artifact_id']}/v{version}/{uid('FILE')}.json"
                metadata=dict(schema_version='1.0',artifact_id=item['artifact_id'],artifact_type=item['artifact_type'],version=version,
                              book_id=manifest['book_id'],run_id=manifest['run_id'],task_id=task['task_id'],attempt_id=task['attempt_id'],
                              producer_role=task['role'],role_version=task['role_version'],policy_version=task['policy_version'],skill_version=task['skill_version'],
                              input_refs=copy.deepcopy(task['input_refs']+task['details'].get('provenance_refs',[])),relative_path=destination,media_type=item['media_type'],content_hash=digest(raw),
                              created_at=now(),validity_status='accepted',impact_status='clean',qa_report_refs=[],
                              supersedes_ref=artifact_ref(old) if old else None,sensitivity='project_private',usage_constraints=['no_automatic_distribution'])
                metadata['execution_mode']=self.state['brief'].get('execution_mode','live')
                metadata['instruction_hash']=task.get('instruction_hash')
                metadata['packet_hash']=task.get('packet_hash')
                prepared.append((metadata,raw,payload))
            candidates={ref_key(a):(a,p) for a,_,p in prepared}
            for metadata,raw,payload in prepared:
                if metadata['artifact_type']=='handoff_summary':
                    source=payload['source_ref']; validate_ref(source)
                    if ref_key(source) in candidates:
                        a,draft=candidates[ref_key(source)]
                        require(a['content_hash']==source['content_hash'],'summary source hash mismatch')
                    else:
                        a=self.check_ref(source); draft=self.read(source)
                    require(a['artifact_type']=='chapter_draft' and draft['chapter_id']==payload['chapter_id'],'summary source chapter mismatch')
                    if source not in metadata['input_refs']: metadata['input_refs'].append(source)
                    anchors={b['id'] for b in draft['blocks']}
                    for field in ('covered_topics','introduced_terms','constraints_and_caveats','open_loops'):
                        for entry in payload[field]:
                            if isinstance(entry,dict) and entry.get('source_anchor'):
                                require(entry['source_anchor'] in anchors,'summary anchor missing')
                if metadata['supersedes_ref']:
                    from .impact import affected_consumers
                    for key in affected_consumers(metadata['supersedes_ref'],self.state['artifacts']):
                        self.state['artifacts'][key]['impact_status']='needs_impact_review'
                    self.state['release']=None
            for metadata,raw,_ in prepared:
                atomic_write(safe_path(self.root,metadata['relative_path']),raw)
                self.state['artifacts'][ref_key(metadata)]=metadata
                self.state['latest'][metadata['artifact_id']]=ref_key(metadata)
            refs=[artifact_ref(a) for a,_,_ in prepared]
            if task['role']=='fact-checker':
                from .claim_cache import reusable_verdicts,remember_verdicts
                from .quality import validate_fact_report
                inputs=[self.check_ref(r) for r in task['input_refs']]
                drafts=[a for a in inputs if a['artifact_type']=='chapter_draft']
                claims=[self.read(artifact_ref(a))['claims'] for a in inputs if a['artifact_type']=='claim_register']
                sources=[artifact_ref(a) for a in inputs if a['artifact_type']=='research_asset']
                assets={self.read(r)['asset_id']:self.read(r) for r in sources}
                for a,_,report in prepared:
                    if a['artifact_type']=='qa_report' and report['verdict']=='pass' and drafts and claims:
                        validate_fact_report(self.read(artifact_ref(drafts[0])),claims[0],report,assets,reusable_verdicts(self,claims[0],sources))
                        for verdict in report.get('claim_verdicts',[]):
                            if verdict.get('reused_from') and verdict['reused_from'] not in a['input_refs']:a['input_refs'].append(verdict['reused_from'])
                        remember_verdicts(self,claims[0],sources,report,artifact_ref(a))
            self.state['submissions'][manifest['submission_id']]={'manifest_hash':digest(canonical(manifest)),'refs':refs}
            requests=[artifact_ref(a) for a,_,_ in prepared if a['artifact_type'] in request_types]
            main_refs=[artifact_ref(a) for a,_,_ in prepared if a['artifact_type'] not in request_types]
            task['status']='blocked' if requests else 'accepted'
            if requests:task['request_refs']=requests
            if main_refs:task['output_refs']=main_refs
        return refs

    def set_status(self,status,reason):
        allowed={'running':{'paused','blocked','cancelled'},'paused':{'running','cancelled'},'blocked':{'running','cancelled'}}
        with self.transaction('run status'):
            require(status in allowed.get(self.state['status'],set()),'invalid run transition')
            from datetime import datetime,timezone
            if status in ('paused','blocked'): self.state['paused_at']=now()
            elif status=='running' and self.state.get('paused_at'):
                elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(self.state.pop('paused_at'))).total_seconds()
                self.state['paused_seconds']=self.state.get('paused_seconds',0)+max(0,elapsed)
            self.state['status']=status; self.state['decisions'].append({'at':now(),'status':status,'reason':reason})
        return copy.deepcopy(self.state)
