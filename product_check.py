"""Conservative English product-boundary check for add and removal requests."""
from grounded import extract

COMMANDS=set('add remove drop delete discard skip omit exclude'.split())
BEFORE=set('please kindly also the a an my of another extra more fewer less just only all some pack packs bottle bottles pieces units packets packet cans boxes jars bags from'.split())
AFTER=set('please thanks now too only more extra fewer less altogether total entirely completely instead from my the cart order basket list for me by units packs packets bottles pieces off'.split())

def needs_product_confirmation(names,turn):
    refs,words=extract(names,turn,True)
    if len(refs)!=1 or '@' not in words:return False
    item=words.index('@')
    verbs=[i for i,w in enumerate(words[:item]) if w in COMMANDS]
    if not verbs:return False
    # Names, including multiword products, have already been masked longest-first.
    left=words[verbs[-1]+1:item]
    right=words[item+1:]
    return any(not w.isdecimal() and w not in BEFORE for w in left) or any(
        not w.isdecimal() and w not in AFTER for w in right)
