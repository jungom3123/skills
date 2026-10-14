"""Build a private source package without test books, caches, or credentials."""
import argparse
import json
import zipfile
from pathlib import Path

def package(source,destination):
    source=Path(source).resolve(); destination=Path(destination).resolve()
    manifest=json.loads((source/'plugin.json').read_text(encoding='utf-8'))
    overlay=json.loads((source/'.codex-plugin/plugin.json').read_text(encoding='utf-8'))
    assert manifest['name']==overlay['name']=='ebook-workflow'
    assert manifest['version']==overlay['version']
    assert len(manifest['extensions']['com.openai']['interface']['shortDescription'])<=30
    skills=sorted(p.parent.name for p in (source/'skills').glob('*/SKILL.md'))
    assert skills==['interview','research-asset']
    assert not destination.is_relative_to(source)
    destination.parent.mkdir(parents=True,exist_ok=True)
    allowed={'plugin.json','README.md','WORKFLOW.md','.codex-plugin','skills','workflow','scripts'}
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob('*')):
            relative=path.relative_to(source)
            if relative.parts[0] not in allowed or '__pycache__' in relative.parts: continue
            if path.is_symlink(): raise ValueError('symlink in package')
            if not path.is_file() or path.suffix not in {'.py','.md','.json','.ps1'}: continue
            archive.write(path,(Path(manifest['name'])/relative).as_posix())
    return destination

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',default='plugins/ebook-workflow');parser.add_argument('--output')
    args=parser.parse_args()
    manifest=json.loads((Path(args.source)/'plugin.json').read_text(encoding='utf-8'))
    output=args.output or f"dist/{manifest['name']}-{manifest['version']}.zip"
    print(package(args.source,output))
