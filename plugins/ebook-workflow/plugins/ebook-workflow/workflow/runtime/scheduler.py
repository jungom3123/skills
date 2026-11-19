from .validation import require, identifier

def validate_graph(chapters):
    require(isinstance(chapters,list) and chapters,'empty dependency graph')
    by_id={identifier(c['chapter_id']):c for c in chapters}
    require(len(by_id)==len(chapters),'duplicate chapter')
    visiting=set(); visited=set()
    def visit(cid):
        require(cid in by_id,'unknown dependency')
        require(cid not in visiting,'strong dependency cycle')
        if cid in visited: return
        visiting.add(cid)
        for predecessor in by_id[cid].get('requires_actual',[]): visit(predecessor)
        for link in by_id[cid].get('context_links',[]):
            require(link in by_id and link!=cid,'invalid context link')
        visiting.remove(cid); visited.add(cid)
    for cid in by_id: visit(cid)
    return chapters

def ready_chapters(chapters,handoff_ready,active=()):
    validate_graph(chapters)
    return [c['chapter_id'] for c in chapters if c['chapter_id'] not in set(handoff_ready)|set(active)
            and set(c.get('requires_actual',[]))<=set(handoff_ready)]
