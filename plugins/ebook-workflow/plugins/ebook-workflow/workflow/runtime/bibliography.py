"""Reader-facing source appendix derived at publication time; manuscripts are never edited."""
from .validation import require

BIBLIOGRAPHY_TITLE='출처 및 참고자료'

def _source_url(block,citation,index):
    links=block.get('links',[]);citations=block.get('citations',[])
    for link in links:
        if link['text'].strip()==citation.strip():return link['url']
    if len(links)==len(citations):return links[index]['url']
    return None

def collect(blocks):
    """Unique sources numbered in first-appearance order; the key is the citation string."""
    entries=[];index={}
    for block in blocks:
        for position,citation in enumerate(block.get('citations',[])):
            key=citation.strip()
            if key not in index:
                index[key]=len(entries)+1
                entries.append({'number':index[key],'text':key,'url':_source_url(block,citation,position)})
    return entries

def markers(block,entries):
    """Numbers to print after a body block; headings never carry markers."""
    if block.get('heading_level'):return []
    numbers={e['text']:e['number'] for e in entries}
    return [numbers[c.strip()] for c in block.get('citations',[])]

def consumed_links(block,entries):
    """Links that only repeat a cited source move to the appendix with it."""
    urls={e['url'] for e in entries if e['url']}
    links=block.get('links',[]);citations=block.get('citations',[])
    consumed={l['url'] for l in links if l['text'].strip() in {c.strip() for c in citations}}
    if not consumed and links and len(links)==len(citations):consumed={l['url'] for l in links}
    return consumed&urls

def expected_parts(manuscript):
    """(label, text) pairs that must appear in order in the rendered document: body, then appendix."""
    blocks=manuscript.get('blocks',[]);parts=[]
    for block in blocks:
        parts.append((block['id'],block['text']))
        parts.extend((block['id'],str(cell)) for row in block.get('table',[]) for cell in row)
    entries=collect(blocks)
    if entries:
        parts.append((BIBLIOGRAPHY_TITLE,BIBLIOGRAPHY_TITLE))
        for entry in entries:
            parts.append((f"source-{entry['number']}",f"{entry['number']}. {entry['text']}"))
            if entry['url']:parts.append((f"source-{entry['number']}",entry['url']))
    return parts

def check_ordered_text(text,parts):
    normalize=lambda value:''.join(value.split())
    haystack=normalize(text);cursor=0
    for label,part in parts:
        position=haystack.find(normalize(part),cursor)
        require(position>=0,f'rendered text missing or out of order: {label}')
        cursor=position+len(normalize(part))
    return True
