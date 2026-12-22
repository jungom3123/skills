"""Deterministic validation; semantic QA is a separate, evidenced agent task."""
import re
from .contracts import ROLES, KINDS

class ValidationError(ValueError):
    pass

def require(condition, reason):
    if not condition:
        raise ValidationError(reason)

def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,95}', value),
            'invalid identifier')
    require(value.upper() not in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(10)],
                                 *[f'LPT{i}' for i in range(10)]}, 'reserved identifier')
    return value

def fields(data, names):
    require(isinstance(data, dict), 'expected object')
    for name in names:
        require(name in data, f'missing {name}')

def text(value, name):
    require(isinstance(value, str) and bool(value.strip()), f'{name} must be nonempty text')
    return value.strip()

def validate_ref(ref):
    fields(ref, ('artifact_id','version','content_hash'))
    identifier(ref['artifact_id'])
    require(type(ref['version']) is int and ref['version'] > 0, 'invalid version')
    require(isinstance(ref['content_hash'],str) and
            re.fullmatch('[a-f0-9]{64}',ref['content_hash']), 'invalid SHA-256')

def validate_submission(data):
    fields(data, ('submission_id','book_id','run_id','task_id','attempt_id','files'))
    for key in ('submission_id','book_id','run_id','task_id','attempt_id'): identifier(data[key])
    require(isinstance(data['files'],list) and data['files'], 'empty submission')
    seen=set()
    for item in data['files']:
        fields(item, ('artifact_id','artifact_type','relative_path','media_type'))
        identifier(item['artifact_id'])
        require(item['artifact_id'].lower() not in seen,'duplicate artifact id')
        seen.add(item['artifact_id'].lower())
        require(item['artifact_type'] in KINDS, 'unknown artifact type')
        text(item['relative_path'],'relative_path')
        require(item['media_type'] in ('application/json','text/markdown','text/plain'),'invalid media type')
        if item.get('content_hash') is not None: validate_ref(dict(artifact_id=item['artifact_id'], version=1, content_hash=item['content_hash']))
    return data

def payload_fields(kind):
    required={
        'persona_set':('personas',), 'interview_questions':('persona_id','questions','mode'),
        'interview_answers':('persona_id','transcript','mode'),
        'interview_record':('persona_id','persona_version','skill_version','data_type','transcript','findings','open_questions'),
        'interview_synthesis':('interview_refs','hypotheses','counterexamples'),
        'research_asset':('asset_id','title','source_url_or_path','access_status','evidence_locators','supported_claims','limitations','usage_rights'),
        'book_bible':('book_type','core','chapters','outline'),
        'chapter_blueprint':('chapter_id','title','purpose','scope','exclusions','output_requirements','keywords','storyline','sections'),
        'dependency_plan':('chapters',), 'chapter_draft':('chapter_id','blocks'),
        'handoff_summary':('chapter_id','source_ref','basis','summary_scope','covered_topics','introduced_terms','constraints_and_caveats','open_loops','unverified_items','read_more_refs'),
        'claim_register':('claims',), 'qa_report':('target_refs','verdict','rules','coverage','reviewer_task'),
        'integrated_manuscript':('chapter_refs','blocks'),
        'context_request':('requester_task','missing_information','why_needed','requested_refs_or_topics','blocking','max_scope','known_versions'),
        'change_request':('target_ref','reason','change_kind')}
    return ['schema_version']+list(required[kind])

def output_schema(kind):
    """What a worker must write. The Coordinator adds the hash of a draft submitted in the same manifest."""
    schema=payload_schema(kind)
    if kind=='handoff_summary':
        ref=schema['properties']['source_ref'];ref['required']=['artifact_id','version'];ref['properties'].pop('content_hash')
    return schema

def payload_schema(kind):
    string={'type':'string'}
    reference={'type':'object','required':['artifact_id','version','content_hash'],'properties':{'artifact_id':string,'version':{'type':'integer','minimum':1},'content_hash':{'type':'string','pattern':'^[a-f0-9]{64}$'}}}
    strings={'type':'array','items':string}
    properties={'schema_version':{'const':'1.0'}}
    if kind=='qa_report':
        properties.update(target_refs={'type':'array','minItems':1,'items':reference},verdict={'enum':['pass','fail','needs_review']},
                          reviewer_task=string,coverage=strings,
                          rules={'type':'array','minItems':1,'items':{'type':'object','required':['id','severity','passed','evidence'],'properties':{'id':string,'severity':{'enum':['critical','major','minor']},'passed':{'type':'boolean'},'evidence':string}}},
                          scores={'type':'object','additionalProperties':{'type':'number','minimum':0,'maximum':4}},
                          sampling_seed={'type':'integer'},selected_claim_ids=strings,
                          claim_verdicts={'type':'array','items':{'type':'object','required':['claim_id','status','reason'],'properties':{'claim_id':string,'status':{'enum':['verified','partially_supported','unsupported','contradicted','not_applicable','needs_review']},'reason':string,'evidence':{'type':'array','items':{'type':'object','required':['asset_id','location']}}}}})
    if kind in ('interview_questions','interview_answers','interview_record'):
        properties.update(persona_id=string,mode={'enum':['Q','A','F','R']})
    if kind=='interview_questions':properties['questions']={'type':'array','items':{'type':'object','required':['topic','question'],'properties':{'topic':string,'question':string}}}
    if kind in ('interview_answers','interview_record'):
        properties['transcript']={'type':'array','items':{'type':'object','required':['turn_id','topic','question','answer'],'properties':{k:string for k in ['turn_id','topic','question','answer']}}}
    if kind=='interview_record':
        properties.update(persona_version=string,skill_version=string,data_type={'const':'simulated_interview'},open_questions=strings,
                          findings={'type':'array','minItems':1,'items':{'type':'object','required':['finding_id','problem','evidence_type','validation_status','evidence_turn_ids'],'properties':{'finding_id':string,'problem':string,'evidence_type':{'const':'simulated_statement'},'validation_status':{'const':'hypothesis'},'evidence_turn_ids':strings}}})
    if kind=='handoff_summary':properties.update(source_ref=reference,basis={'const':'observed'},summary_scope={'const':'own_chapter_only'})
    if kind in ('chapter_draft','integrated_manuscript'):
        block={'type':'object','required':['id','text','content_type'],'properties':{'id':string,'text':string,'content_type':{'enum':['external_fact','procedure','author_view','author_experience','fiction','hypothetical_example','simulated_statement']},'heading_level':{'type':'integer','minimum':1,'maximum':3},'footnotes':strings,'citations':strings,'table':{'type':'array','minItems':1,'items':{'type':'array','minItems':1}},'links':{'type':'array','items':{'type':'object','required':['text','url'],'properties':{'text':string,'url':string}}},'author_source':{'type':'object','required':['material_id','locator']}}}
        properties.update(blocks={'type':'array','minItems':1,'items':block},chapter_id=string)
    if kind=='claim_register':
        properties['claims']={'type':'array','items':{'type':'object','required':['id','chapter_id','block_id','risk','content_type','text'],'properties':{'id':string,'chapter_id':string,'block_id':string,'risk':{'enum':['high','medium','low']},'content_type':string,'text':string,'conditions':strings,'scope':string,'as_of':string,'source_refs':{'type':'array','items':reference}}}}
    chapter={'type':'string','pattern':'CH[0-9]{2,}'}
    if kind=='persona_set':
        properties['personas']={'type':'array','items':{'type':'object','required':['persona_id'],'properties':{'persona_id':{'type':'string','pattern':'PERSONA-[0-9]{2,}'}}}}
    if kind=='dependency_plan':
        properties['chapters']={'type':'array','minItems':1,'items':{'type':'object','required':['chapter_id','requires_actual','context_links'],'properties':{'chapter_id':chapter,'requires_actual':strings,'context_links':strings,'scope':string}}}
    keywords={'type':'array','minItems':1,'items':string}
    if kind=='chapter_blueprint':
        section={'type':'object','required':['section_id','title','purpose','keywords','storyline'],'properties':{'section_id':{'type':'string','pattern':'CH[0-9]{2,}-S[0-9]{2,}'},'title':string,'purpose':string,'keywords':keywords,'storyline':string}}
        properties.update(chapter_id=chapter,title=string,purpose=string,scope=string,exclusions=strings,output_requirements=strings,keywords=keywords,
                          storyline={'type':'object','required':['hook','beats','payoff'],'properties':{'hook':string,'beats':{'type':'array','minItems':2,'items':string},'payoff':string}},
                          sections={'type':'array','minItems':1,'items':section})
    if kind=='book_bible':
        voice={'type':'object','required':['register','stance','rhythm','avoid','sample'],'properties':{'register':string,'stance':string,'rhythm':string,'avoid':strings,'sample':string}}
        core={'type':'object','required':['reader_start','reader_outcome','through_line','voice'],'properties':{'reader_start':string,'reader_outcome':string,'through_line':string,'voice':voice}}
        properties.update(book_type={'enum':['practical','essay','fiction','mixed']},core=core,chapters={'type':'array','minItems':1,'items':chapter},
                          outline={'type':'array','minItems':1,'items':{'type':'object','required':['chapter_id','title','keywords','storyline'],'properties':{'chapter_id':chapter,'title':string,'keywords':keywords,'storyline':string}}})
    if kind=='research_asset':
        properties.update(access_status={'enum':['available','partial','unavailable']},supported_claims=strings,
                          evidence_locators={'type':'array','items':{'type':'object','required':['claim_id','location','excerpt'],'properties':{'claim_id':string,'location':string,'excerpt':string}}})
    if kind=='interview_synthesis':properties['interview_refs']={'type':'array','minItems':10,'items':reference}
    if kind=='integrated_manuscript':properties['chapter_refs']={'type':'array','minItems':1,'items':reference}
    return {'type':'object','required':payload_fields(kind),'properties':properties}

def validate_shape(value,schema,path='payload'):
    kind=schema.get('type')
    tests={'object':lambda x:isinstance(x,dict),'array':lambda x:isinstance(x,list),'string':lambda x:isinstance(x,str),
           'boolean':lambda x:type(x) is bool,'integer':lambda x:type(x) is int,'number':lambda x:type(x) in (int,float)}
    if kind:require(tests[kind](value),f'{path}: expected {kind}')
    if 'const' in schema:require(value==schema['const'],f'{path}: wrong constant')
    if 'enum' in schema:require(value in schema['enum'],f'{path}: unsupported value')
    if 'minimum' in schema:require(value>=schema['minimum'],f'{path}: below minimum')
    if 'maximum' in schema:require(value<=schema['maximum'],f'{path}: above maximum')
    if 'pattern' in schema:require(re.fullmatch(schema['pattern'],value),f'{path}: invalid format')
    if kind=='object':
        fields(value,schema.get('required',[]))
        for key,item in value.items():
            child=schema.get('properties',{}).get(key,schema.get('additionalProperties'))
            if isinstance(child,dict):validate_shape(item,child,path+'.'+key)
    if kind=='array':
        require(len(value)>=schema.get('minItems',0),f'{path}: insufficient items')
        for index,item in enumerate(value):validate_shape(item,schema.get('items',{}),f'{path}[{index}]')

def validate_payload(kind, data):
    require(kind in KINDS, 'unknown payload')
    fields(data, payload_fields(kind))
    validate_shape(data,payload_schema(kind))
    require(data['schema_version']=='1.0','unsupported schema version')
    if kind in ('chapter_draft','integrated_manuscript'):
        require(isinstance(data['blocks'],list) and data['blocks'],'empty manuscript')
        ids=[]
        for block in data['blocks']:
            fields(block,('id','text','content_type'))
            identifier(block['id']); text(block['text'],'block text'); ids.append(block['id'])
            require(block['content_type'] in {'external_fact','procedure','author_view','author_experience','fiction','hypothetical_example','simulated_statement'},'content type')
        require(len(ids)==len(set(ids)),'duplicate block anchor')
    if kind=='handoff_summary':
        validate_ref(data['source_ref'])
        require(data['basis']=='observed' and data['summary_scope']=='own_chapter_only','handoff must describe own actual draft')
    return data
