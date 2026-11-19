from .validation import require
from .policy import baseline

RESOURCE_POLICY=baseline()['resources']
LIMITS={'attempts':RESOURCE_POLICY['max_root_dispatched_task_attempts'],'searches':RESOURCE_POLICY['max_research_search_requests'],'seconds':RESOURCE_POLICY['max_automatic_run_seconds']}

def admit(usage,inflight,proposed,essential=False,policy=None):
    policy=policy or RESOURCE_POLICY
    limits={'attempts':policy['max_root_dispatched_task_attempts'],'searches':policy['max_research_search_requests'],'seconds':policy['max_automatic_run_seconds']}
    projected={k:usage.get(k,0)+inflight.get(k,0)+proposed.get(k,0) for k in limits}
    for collection in (usage,inflight,proposed):
        require(all(type(v) in (int,float) and v>=0 and v<float('inf') for v in collection.values()),'invalid resource count')
    fraction=1 if essential else 1-policy['qa_and_publishing_reserve_fraction']
    exceeded=[k for k,v in projected.items() if v>limits[k]*fraction]
    return {'allowed':not exceeded,'warning':any(v>=policy['warning_fraction']*limits[k] for k,v in projected.items()),
            'projected':projected,'exceeded':exceeded,'monetary_cost':None,'monetary_status':'unknown'}
