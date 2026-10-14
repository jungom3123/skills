from .validation import require

def validate_integration(manuscript,chapters):
    expected_refs=[ref for ref,_ in chapters]
    require(manuscript['chapter_refs']==expected_refs,'integrated chapter refs/order mismatch')
    blocks=[block for _,chapter in chapters for block in chapter['blocks']]
    require(manuscript['blocks']==blocks,'integration changes or omits source blocks; revise source chapters and their QA first')
    return True
