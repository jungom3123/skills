"""Build a private source package without test books, caches, or credentials."""
import argparse
import json
import zipfile
from pathlib import Path

def package(source,destination):
    source=Path(source).resolve(); destination=Path(destination).resolve()
    manifest=json.loads((source/'.claude-plugin/plugin.json').read_text(encoding='utf-8'))
    assert manifest['name']=='ebook-workflow'
    market=json.loads((source.parents[1]/'.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
    entry=next(p for p in market['plugins'] if p['name']==manifest['name'])
    assert entry.get('version')==manifest['version'],'marketplace version differs from plugin manifest'
    skills=sorted(p.parent.name for p in (source/'skills').glob('*/SKILL.md'))
    assert skills==['interview','research-asset']
    assert not destination.is_relative_to(source)
    destination.parent.mkdir(parents=True,exist_ok=True)
    allowed={'.claude-plugin','agents','README.md','WORKFLOW.md','skills','workflow','scripts'}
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
    manifest=json.loads((Path(args.source)/'.claude-plugin/plugin.json').read_text(encoding='utf-8'))
    output=args.output or f"dist/{manifest['name']}-{manifest['version']}.zip"
    print(package(args.source,output))
