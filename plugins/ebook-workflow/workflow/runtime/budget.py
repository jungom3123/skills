from .validation import require

LIMITS={'attempts':200,'searches':120,'seconds':14400}

def admit(usage,inflight,proposed,essential=False):
    projected={k:usage.get(k,0)+inflight.get(k,0)+proposed.get(k,0) for k in LIMITS}
    for collection in (usage,inflight,proposed):
        require(all(type(v) in (int,float) and v>=0 and v<float('inf') for v in collection.values()),'invalid resource count')
    fraction=1 if essential else .8
    exceeded=[k for k,v in projected.items() if v>LIMITS[k]*fraction]
    return {'allowed':not exceeded,'warning':any(v>=.8*LIMITS[k] for k,v in projected.items()),
            'projected':projected,'exceeded':exceeded,'monetary_cost':None,'monetary_status':'unknown'}
