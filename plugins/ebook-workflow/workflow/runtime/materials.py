from pathlib import Path
from .contracts import uid,digest
from .storage import safe_path,atomic_write
from .validation import require

def import_materials(root,book_id,items):
    require(isinstance(items,list),'materials must be a list')
    result=[]
    for item in items:
        source=Path(item['path']).expanduser().resolve()
        require(source.is_file(),'source material missing')
        require(item.get('purpose','research') in ('research','author_perspective'),'invalid material purpose')
        require(source.suffix.lower() in ('.md','.txt','.json','.pdf','.docx','.csv','.png','.jpg','.jpeg'),'unsupported material format')
        require(source.stat().st_size<=50*1024*1024,'material exceeds 50 MiB; split input')
        raw=source.read_bytes();mid=uid('INPUT');relative=f'books/{book_id}/inputs/{mid}/source{source.suffix.lower()}'
        atomic_write(safe_path(root,relative),raw)
        result.append({'material_id':mid,'relative_path':relative,'content_hash':digest(raw),'original_name':source.name,
                       'purpose':item.get('purpose','research'),'sensitivity':'private','external_search_allowed':False})
    return result

def validate_author_attribution(blocks,materials):
    allowed={m['material_id'] for m in materials if m['purpose']=='author_perspective'}
    for block in blocks:
        if block['content_type']=='author_experience' or block.get('attributed_to_author'):
            source=block.get('author_source',{})
            require(source.get('material_id') in allowed and bool(source.get('locator')),'author attribution requires supplied source and location')
