from pathlib import Path
from .contracts import canonical,digest,uid,now,artifact_ref
from .quality import evaluate_gates,review_coverage,editorial_requirements
from .validation import require,ValidationError
from .storage import atomic_write,safe_path

def validate_page_review(render,reviews):
    require(isinstance(render.get('pages'),list) and bool(render['pages']),'nonempty page renders required')
    require(len(reviews)==len(render['pages']),'every rendered page requires visual review')
    indexed={r['page']:r for r in reviews}
    require(len(indexed)==len(reviews),'duplicate page review')
    for page in render['pages']:
        review=indexed.get(page['page'],{})
        require(review.get('hash')==page['hash'] and review.get('passed') is True and bool(review.get('evidence')),'unreviewed or changed page')
    return True

def validate_render_files(c,render,payload):
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
    from PIL import Image
    from zipfile import BadZipFile
    for kind in ('docx','pdf'):
        path=Path(render[kind+'_path']).resolve()
        require(path.is_relative_to(c.root),'release path outside project')
        safe_path(c.root,path.relative_to(c.root).as_posix())
        require(digest(path.read_bytes())==render[kind+'_hash'],'output file changed')
    try:
        doc=Document(render['docx_path']); pdf=PdfReader(render['pdf_path'])
        doc_text=''.join(node.text or '' for node in doc.element.body.iter() if node.tag.endswith('}t'))
        pdf_text=''.join(page.extract_text() or '' for page in pdf.pages)
        require(len(pdf.pages)>0 and len(render['pages'])==len(pdf.pages),'render page count mismatch')
        require([p['page'] for p in render['pages']]==list(range(1,len(pdf.pages)+1)),'page sequence mismatch')
        for page in render['pages']:
            path=Path(page['path']).resolve();require(path.is_relative_to(c.root),'page outside project')
            safe_path(c.root,path.relative_to(c.root).as_posix())
            require(digest(path.read_bytes())==page['hash'],'page image changed')
            with Image.open(path) as image: image.verify()
    except (OSError,ValueError,KeyError,PackageNotFoundError,PdfReadError,BadZipFile) as exc:
        raise ValidationError('invalid document or page render') from exc
    normalize=lambda t:''.join(t.split())
    for text in (doc_text,pdf_text):
        text=normalize(text);cursor=0
        for block in payload['blocks']:
            parts=[block['text']]+[str(cell) for row in block.get('table',[]) for cell in row]
            for part in parts:
                position=text.find(normalize(part),cursor)
                require(position>=0,'output block/cell correspondence or order mismatch')
                cursor=position+len(normalize(part))
    return True

def register_render(c,render):
    with c.transaction('register rendering'):
        require(c.state['phase']=='publication','publication phase required')
        payload=c.read(render['source_ref'])
        require(render['frozen_hash']==digest(canonical(payload)),'frozen source changed')
        validate_render_files(c,render,payload)
        result=dict(render,render_id=uid('RENDER'))
        c.state.setdefault('renders',{})[result['render_id']]={'render':result,'hash':digest(canonical(result))}
    return result

def validate_approval(release,evidence):
    require(evidence.get('source')=='human' and bool(evidence.get('message')) and bool(evidence.get('event_id')),'explicit human approval evidence required')
    require(evidence.get('manifest_hash')==release['manifest_hash'],'approval targets wrong release')
    return True

def prepare_release(c,render,reviews):
    from .flow import artifacts
    with c.transaction('prepare final review'):
        require(c.state['phase']=='publication','publication phase required')
        require(c.state['brief'].get('execution_mode','live')=='live','simulation cannot become a real release')
        registered=c.state.get('renders',{}).get(render.get('render_id'))
        require(registered and registered['hash']==digest(canonical(render)),'unregistered or changed render manifest')
        manuscript=c.check_ref(render['source_ref']); payload=c.read(render['source_ref'])
        require(manuscript['artifact_type']=='integrated_manuscript','integrated manuscript required')
        require(render['frozen_hash']==digest(canonical(payload)),'frozen manuscript mismatch')
        qa=[c.read(artifact_ref(a)) for a in artifacts(c,'qa_report') if a['producer_role']=='editor' and render['source_ref'] in c.read(artifact_ref(a))['target_refs']]
        evaluate_gates(qa,*editorial_requirements(c.state['brief']['book_type'],'final'))
        require(review_coverage(render['source_ref'],[b['id'] for b in payload['blocks']],qa)['complete'],'incomplete editorial coverage')
        validate_page_review(render,reviews)
        validate_render_files(c,render,payload)
        for kind in ('docx','pdf'):
            path=Path(render[kind+'_path']).resolve()
            require(path.is_relative_to(c.root),'release must be inside production project')
            safe_path(c.root,path.relative_to(c.root).as_posix())
            require(digest(path.read_bytes())==render[kind+'_hash'],'output changed')
        release={'release_id':uid('RELEASE'),'created_at':now(),'render':render,'page_reviews':reviews,'qa':qa,
                 'usage':c.state['usage'],'limits':['Model cost unknown; role boundaries are policy and detection.'],
                 'sources':[{'ref':artifact_ref(a),'asset':c.read(artifact_ref(a))} for a in artifacts(c,'research_asset')],
                 'author_perspective_refs':c.state['brief']['author_perspective_refs'],
                 'revision_history':[entry for entry in c.state['decisions'] if any(k in entry for k in ('old','revision_request','failure'))],
                 'approval':None}
        release['manifest_hash']=digest(canonical(release))
        c.state['release']=release; c.state['status']='ready_for_final_review'
        atomic_write(safe_path(c.root,f"books/{c.state['brief']['book_id']}/releases/{release['release_id']}.json"),canonical(release))
    return release

def approve_release(c,evidence):
    with c.transaction('human approval'):
        require(c.state['status']=='ready_for_final_review' and c.state.get('release'),'release not ready')
        release=c.state['release']; validate_approval(release,evidence)
        c.check_ref(release['render']['source_ref'])
        validate_render_files(c,release['render'],c.read(release['render']['source_ref']))
        for kind in ('docx','pdf'):
            require(digest(Path(release['render'][kind+'_path']).read_bytes())==release['render'][kind+'_hash'],'changed output requires new approval')
        release['approval']=dict(evidence,at=now()); c.state['status']='completed'
    return c.state
