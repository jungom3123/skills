"""Local journal primitives. No OS access isolation is claimed for child agents."""
import json
import os
import re
import ctypes
from pathlib import Path
from uuid import uuid4
from .contracts import canonical, digest
from .validation import require, ValidationError

def safe_path(root, relative):
    root=Path(root).resolve()
    require(isinstance(relative,str) and relative and '\\' not in relative,'use relative POSIX paths')
    parts=relative.split('/')
    for part in parts:
        require(part not in ('','..','.') and ':' not in part and not part.endswith((' ','.')),
                'unsafe path component')
        require(not re.match(r'(?i)^(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\.|$)',part),'reserved path')
        require(not any(ord(c)<32 or c in '<>"|?*' for c in part),'unsafe path character')
    result=root
    for part in parts:
        result=result/part
        if result.exists() or result.is_symlink():
            if os.name=='nt':
                buffer=ctypes.create_unicode_buffer(32768)
                try: native_path=str(result.relative_to(Path.cwd().resolve()))
                except ValueError: native_path=str(result)
                length=ctypes.windll.kernel32.GetLongPathNameW(native_path,buffer,len(buffer))
                if 0<length<len(buffer):
                    require(Path(buffer.value).name==part,'filesystem alias rejected')
                else:
                    # Sandboxes may deny ancestor enumeration to this API while
                    # granting the project itself. Check this component locally.
                    require(part in {entry.name for entry in result.parent.iterdir()},'filesystem alias rejected')
            stat=result.lstat()
            require(not result.is_symlink() and not (getattr(stat,'st_file_attributes',0)&0x400),'reparse point rejected')
            require(not result.is_file() or stat.st_nlink==1,'hardlink rejected')
    require(result.resolve().is_relative_to(root),'path escapes project')
    return result

def atomic_write(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if temp.exists(): temp.unlink()

class ProjectLock:
    def __init__(self, root): self.root=Path(root); self.stream=None
    def __enter__(self):
        self.root.mkdir(parents=True,exist_ok=True)
        path=safe_path(self.root,'.workflow/coordinator.lock'); path.parent.mkdir(exist_ok=True)
        self.stream=path.open('a+b'); self.stream.seek(0,2)
        if self.stream.tell()==0: self.stream.write(b'0'); self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            self.stream.close(); self.stream=None
            raise ValidationError('coordinator lock held') from exc
        return self
    def __exit__(self,*args):
        if self.stream:
            if os.name=='nt':
                import msvcrt
                self.stream.seek(0); msvcrt.locking(self.stream.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(),fcntl.LOCK_UN)
            self.stream.close()

def replay(root):
    directory=safe_path(root,'.workflow/journal')
    state={}; previous='0'*64; sequence=0
    if not directory.exists(): return state,previous,sequence
    for file in sorted(directory.glob('*.json')):
        safe_path(root,file.relative_to(root).as_posix())
        try:
            event=json.loads(file.read_bytes()); checksum=event.pop('checksum')
            require(digest(canonical(event))==checksum,'journal checksum mismatch')
            require(event['previous']==previous and event['sequence']==sequence+1,'journal chain broken')
            require(file.name==f"{event['sequence']:08}.json",'journal sequence filename mismatch')
        except (ValueError,KeyError,TypeError) as exc:
            raise ValidationError(f'journal damaged: {file.name}') from exc
        state=event['state']; previous=checksum; sequence=event['sequence']
    return state,previous,sequence

def commit(root,state,reason,previous,sequence):
    event={'sequence':sequence+1,'previous':previous,'reason':reason,'state':state}
    event['checksum']=digest(canonical(event))
    path=safe_path(root,f'.workflow/journal/{sequence+1:08}.json')
    require(not path.exists(),'journal event already exists')
    atomic_write(path,canonical(event))
    atomic_write(safe_path(root,'.workflow/state.json'),canonical(state))
