from .validation import require
from .policy import baseline

RESOURCE_POLICY=baseline()['resources']

def admit(usage,inflight,proposed,essential=False,policy=None):
    policy=policy or RESOURCE_POLICY
    # 2026-10-22 user decision: attempts and run time are recorded, never limited. Only searches are capped.
    limit=policy['max_research_search_requests']
    projected={k:usage.get(k,0)+inflight.get(k,0)+proposed.get(k,0) for k in ('attempts','searches','seconds')}
    for collection in (usage,inflight,proposed):
        require(all(type(v) in (int,float) and v>=0 and v<float('inf') for v in collection.values()),'invalid resource count')
    fraction=1 if essential else 1-policy['qa_and_publishing_reserve_fraction']
    # A dispatch that proposes no searches must not be stopped by the search reserve.
    exceeded=['searches'] if proposed.get('searches',0)>0 and projected['searches']>limit*fraction else []
    return {'allowed':not exceeded,'warning':projected['searches']>=policy['warning_fraction']*limit,
            'projected':projected,'exceeded':exceeded,'monetary_cost':None,'monetary_status':'unknown'}
