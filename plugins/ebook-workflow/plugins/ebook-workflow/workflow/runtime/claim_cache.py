from .contracts import canonical,digest
from .validation import ValidationError

def verification_key(claim,source_refs):
    names=('text','scope','conditions','as_of')
    if not source_refs or any(k not in claim for k in names):return None
    return digest(canonical({'claim':{k:claim[k] for k in names},'sources':sorted(source_refs,key=lambda r:(r['artifact_id'],r['version']))}))

def reusable_verdicts(c,claims,source_refs):
    results={}
    for claim in claims:
        key=verification_key(claim,source_refs);cached=c.state.get('verification_cache',{}).get(key)
        if cached:
            try:
                c.check_ref(cached['qa_ref'])
                for ref in source_refs:c.check_ref(ref)
            except ValidationError:continue
            results[claim['id']]=cached
    return results

def remember_verdicts(c,claims,source_refs,report,qa_ref):
    verdicts={v['claim_id']:v for v in report.get('claim_verdicts',[])}
    for claim in claims:
        key=verification_key(claim,source_refs);verdict=verdicts.get(claim['id'])
        if key and verdict and verdict['status']=='verified' and not verdict.get('reused_from'):
            c.state.setdefault('verification_cache',{})[key]={'claim_id':claim['id'],'qa_ref':qa_ref,'source_refs':source_refs,'verdict':verdict,'key':key}
