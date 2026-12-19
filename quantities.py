"""Conservative preview-only number handling, excluded from model scores."""
import re
WORDS={w:str(i) for i,group in enumerate(('zero शून्य','one एक ek','two दो दोन don','three तीन teen tin','four चार char chaar','five पाँच पांच पाच paanch','six छह सहा','seven सात','eight आठ','nine नौ नऊ','ten दस दहा')) for w in group.split()}

def normalize(text):
    parts=text.split()
    out=[]
    for i,word in enumerate(parts):
        w=word.casefold()
        nxt=parts[i+1].casefold() if i+1<len(parts) else ''
        if w=='do' and nxt in ('kam','hi','aur','extra','packet','pack'):w='two'
        out.append(str(int(w)) if w.isdecimal() else WORDS.get(w,word))
    return ' '.join(out)

def conflict(text,program):
    for turn,ops in zip(text.split('/'),program,strict=True):
        numbers=[int(w) for w in turn.split() if w.isdecimal()]
        if not numbers or ops==[['ask']]:continue
        if len(numbers)!=1 or len(ops)!=1 or ops[0][0] not in ('set','add'):return True
        if abs(ops[0][2])!=numbers[0]:return True
    return False
