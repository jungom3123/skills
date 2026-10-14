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
        self.root=self.root.resolve(); self.state={}

    def _load(self):
        self.state,previous,sequence=replay(self.root)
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
        with self.transaction('start'):
            require(not self.state or self.state['status'] in ('completed','cancelled'),'active project run exists')
            require(not safe_path(self.root,f"books/{brief['book_id']}").exists(),'book id already used')
            self.state={'schema_version':'1.0','run_id':uid('RUN'),'brief':brief,'status':'running','phase':'persona_design',
                        'created_at':now(),'tasks':{},'artifacts':{},'latest':{},'submissions':{},'decisions':[],
                        'usage':{'attempts':0,'searches':0,'seconds':0},'release':None}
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
        from .contracts import KINDS
        require(isinstance(output_types,list) and output_types and set(output_types)<=KINDS,'invalid output contract')
        with self.transaction('issue'):
            require(self.state.get('status')=='running','run not running')
            require(task_id not in self.state['tasks'],'task already exists')
            for ref in input_refs or []: self.check_ref(ref)
            attempt=uid('ATTEMPT')
            directory=f"books/{self.state['brief']['book_id']}/submissions/{self.state['run_id']}/{task_id}/{attempt}"
            safe_path(self.root,directory).mkdir(parents=True)
            task=dict(task_id=task_id,role=role,attempt_id=attempt,status='running',output_types=output_types,
                      input_refs=input_refs or [],submission_dir=directory,details=details or {},agent_id=None,
                      role_version='1.0',policy_version='1.0',skill_version='1.0' if role in ('interview','research') else None)
            self.state['tasks'][task_id]=task
        return copy.deepcopy(task)

    def cancel(self,task_id):
        with self.transaction('cancel task'):
            task=self.state['tasks'][task_id]; task['status']='cancelled'
            task['cancel_requested']=True

    def accept(self,manifest):
        validate_submission(manifest)
        with self.transaction('accept submission'):
            existing=self.state['submissions'].get(manifest['submission_id'])
            if existing:
                require(existing['manifest_hash']==digest(canonical(manifest)),'submission id collision')
                return existing['refs']
            require(manifest['book_id']==self.state['brief']['book_id'] and manifest['run_id']==self.state['run_id'],'wrong run')
            task=self.state['tasks'].get(manifest['task_id'])
            require(task and task['status'] in ('running','submitted') and task['attempt_id']==manifest['attempt_id'],'inactive or old attempt')
            for ref in task['input_refs']: self.check_ref(ref)
            require(set(f['artifact_type'] for f in manifest['files'])==set(task['output_types']),'output contract mismatch')
            prepared=[]
            for item in manifest['files']:
                path=safe_path(self.root,task['submission_dir']+'/'+item['relative_path'])
                require(path.is_file(),'missing submission file')
                raw=path.read_bytes(); require(digest(raw)==item['content_hash'],'submitted hash mismatch')
                require(item['media_type']=='application/json','v1 payloads must use JSON with stable block IDs')
                payload=validate_payload(item['artifact_type'],json.loads(raw))
                oldkey=self.state['latest'].get(item['artifact_id']); old=self.state['artifacts'].get(oldkey)
                if old: require(old['producer_role']==task['role'] and old['artifact_type']==item['artifact_type'],'artifact ownership/type conflict')
                else: require(item['artifact_id'].casefold() not in {k.casefold() for k in self.state['latest']},'artifact id alias')
                version=old['version']+1 if old else 1
                destination=f"books/{manifest['book_id']}/artifacts/{item['artifact_id']}/v{version}/{uid('FILE')}.json"
                metadata=dict(schema_version='1.0',artifact_id=item['artifact_id'],artifact_type=item['artifact_type'],version=version,
                              book_id=manifest['book_id'],run_id=manifest['run_id'],task_id=task['task_id'],attempt_id=task['attempt_id'],
                              producer_role=task['role'],role_version=task['role_version'],policy_version=task['policy_version'],skill_version=task['skill_version'],
                              input_refs=copy.deepcopy(task['input_refs']),relative_path=destination,media_type=item['media_type'],content_hash=digest(raw),
                              created_at=now(),validity_status='accepted',impact_status='clean',qa_report_refs=[],
                              supersedes_ref=artifact_ref(old) if old else None,sensitivity='project_private',usage_constraints=['no_automatic_distribution'])
                prepared.append((metadata,raw,payload))
            for metadata,raw,_ in prepared:
                atomic_write(safe_path(self.root,metadata['relative_path']),raw)
                self.state['artifacts'][ref_key(metadata)]=metadata
                self.state['latest'][metadata['artifact_id']]=ref_key(metadata)
            refs=[artifact_ref(a) for a,_,_ in prepared]
            self.state['submissions'][manifest['submission_id']]={'manifest_hash':digest(canonical(manifest)),'refs':refs}
            task['status']='accepted'; task['output_refs']=refs
        return refs

    def set_status(self,status,reason):
        allowed={'running':{'paused','blocked','cancelled'},'paused':{'running','cancelled'},'blocked':{'running','cancelled'}}
        with self.transaction('run status'):
            require(status in allowed.get(self.state['status'],set()),'invalid run transition')
            self.state['status']=status; self.state['decisions'].append({'at':now(),'status':status,'reason':reason})
        return copy.deepcopy(self.state)
