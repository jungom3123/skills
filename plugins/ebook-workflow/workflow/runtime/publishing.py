"""DOCX -> PDF -> page images, with no fallback to an unreviewed PDF."""
import json
import shutil
import subprocess
from pathlib import Path
from .contracts import canonical,digest,uid
from .validation import require,validate_payload,ValidationError
from .storage import atomic_write
from .docx_builder import build_docx,DOCUMENT_FONT

def freeze_manuscript(manuscript,source_ref):
    validate_payload('integrated_manuscript',manuscript)
    return {'source_ref':source_ref,'manuscript':manuscript,'frozen_hash':digest(canonical(manuscript))}

def render_docx(docx_path,output_dir,renderer='word'):
    docx_path=Path(docx_path).resolve(); output_dir=Path(output_dir).resolve()
    require(docx_path.is_file(),'missing DOCX')
    output_dir.mkdir(parents=True,exist_ok=True); pdf=output_dir/'book.pdf'
    require(not pdf.exists(),'render output must be fresh')
    if renderer=='word':
        script=Path(__file__).resolve().parents[2]/'scripts'/'render_with_word.ps1'
        command=['powershell.exe','-NoProfile','-NonInteractive','-STA','-File',str(script),'-InputPath',str(docx_path),'-OutputPath',str(pdf)]
    elif renderer=='libreoffice':
        soffice=shutil.which('soffice'); require(soffice,'LibreOffice is unavailable')
        profile=(output_dir/'lo-profile').as_uri()
        command=[soffice,f'-env:UserInstallation={profile}','--headless','--convert-to','pdf','--outdir',str(output_dir),str(docx_path)]
    else: raise ValidationError('unsupported renderer')
    try: run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=55)
    except (OSError,subprocess.TimeoutExpired) as exc: raise ValidationError(f'DOCX renderer unavailable: {exc}') from exc
    (output_dir/'renderer.txt').write_text(run.stdout+'\n'+run.stderr,encoding='utf-8')
    if renderer=='libreoffice' and (output_dir/(docx_path.stem+'.pdf')).is_file():
        (output_dir/(docx_path.stem+'.pdf')).replace(pdf)
    require(run.returncode==0 and pdf.is_file(),'DOCX rendering failed; inspect renderer.txt')
    poppler=shutil.which('pdftoppm'); require(poppler,'PDF page renderer unavailable')
    run=subprocess.run([poppler,'-png','-r','110',str(pdf),str(output_dir/'page')],capture_output=True,timeout=55)
    require(run.returncode==0,'PDF page rendering failed')
    from pypdf import PdfReader
    reader=PdfReader(str(pdf)); pages=sorted(output_dir.glob('page-*.png'))
    require(len(pages)==len(reader.pages) and pages,'page render count mismatch')
    return {'pdf_path':str(pdf),'pdf_hash':digest(pdf.read_bytes()),'renderer':renderer,
            'renderer_details':(output_dir/'renderer.txt').read_text(encoding='utf-8'),
            'pages':[{'page':i+1,'path':str(p),'hash':digest(p.read_bytes())} for i,p in enumerate(pages)],
            'extracted_text':'\n'.join(page.extract_text() or '' for page in reader.pages)}

def publish(frozen,output_dir,renderer='word',project_root=None):
    output_dir=Path(output_dir); require(not output_dir.exists(),'publication needs a fresh version directory')
    output_dir.mkdir(parents=True)
    atomic_write(output_dir/'frozen.json',canonical(frozen))
    docx=build_docx(frozen['manuscript'],output_dir/'book.docx',project_root)
    rendered=render_docx(docx,output_dir/'render',renderer)
    normalize=lambda text:''.join(text.split())
    actual=normalize(rendered['extracted_text'])
    missing=[b['id'] for b in frozen['manuscript']['blocks'] if any(normalize(part) not in actual for part in [b['text']]+[str(cell) for row in b.get('table',[]) for cell in row])]
    require(not missing,'PDF text correspondence missing blocks: '+','.join(missing))
    result=dict(rendered,docx_path=str(docx.resolve()),docx_hash=digest(docx.read_bytes()),source_ref=frozen['source_ref'],
                frozen_hash=frozen['frozen_hash'],template_version='1.1',font=DOCUMENT_FONT,content_correspondence='text_blocks_checked',visual_status='pending')
    atomic_write(output_dir/'render-result.json',canonical(result))
    return result
