def decide_retry(history,failure):
    kind=failure.get('kind','quality')
    if kind in ('permission','auth','unsupported','rights','safety','missing_input'):
        return {'action':'blocked','reason':kind,'delay_seconds':0}
    attempts=[r for r in history if r.get('kind','quality')==kind]+[failure]
    if kind=='transient':
        return {'action':'failed' if len(attempts)>=5 else 'retry',
                'reason':'technical_attempt_limit','delay_seconds':min(60,max(float(failure.get('retry_after',0)),2**len(attempts)))}
    signature=lambda f:tuple(f.get(k) for k in ('rule_id','target_id','root_cause_category'))
    count=sum(signature(f)==signature(failure) for f in attempts)
    stop=count>=3 or len(attempts)>=6
    return {'action':'blocked' if stop else 'revise','reason':'same_cause_limit' if count>=3 else 'quality_attempt_limit',
            'change_approach':count==2,'delay_seconds':0}
