from .validation import validate_payload, require, fields

def validate_research_asset(asset):
    validate_payload('research_asset',asset)
    require(asset['access_status'] in {'available','partial','unavailable'},'invalid access status')
    if asset['supported_claims']:
        require(asset['access_status']=='available' and bool(asset['evidence_locators']),'cannot support claims without original source')
    for locator in asset['evidence_locators']:
        fields(locator,('location','excerpt','claim_id'))
        require(locator['location'] and locator['excerpt'],'source location and actual excerpt required')
    fields(asset,('author_or_publisher','published_at','updated_at','retrieved_at','source_type','conflicting_sources','snapshot_ref','content_hash'))
    if asset.get('valid_until'):
        from datetime import datetime,timezone
        expires=datetime.fromisoformat(asset['valid_until'])
        require(expires.tzinfo is not None and expires>datetime.now(timezone.utc),'source verification expired')
    require(asset['source_type']!='simulated_interview' or not asset['supported_claims'],'interview is not external evidence')
    return asset
