"""Normalize explicit counts before inference, preserving product names and imperative do."""
import re
from quantities import WORDS

def canonical(names, message):
    boundary=r'[\w\u0900-\u097f]'
    choices=sorted(names,key=len,reverse=True)
    products='|'.join(re.escape(p) for p in choices)
    digit_words='|'.join(re.escape(w) for w in WORDS if w!='दो')
    pattern=rf'(?<!{boundary})(?:(?P<product>{products})|(?P<count>do|दो)(?=\s+(?:kam|hi|aur|extra|packet|pack|कम|ही|और|पैकेट)(?!{boundary}))|(?P<number>{digit_words}|\d+))(?!{boundary})'
    def convert(m):
        token=m.group()
        if m.lastgroup=='product':return token
        if m.lastgroup=='count':return '2'
        return str(int(token)) if token.isdecimal() else WORDS[token.casefold()]
    return re.sub(pattern,convert,message,flags=re.I)
