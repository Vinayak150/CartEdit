"""Reference semantics for a proposed model. No shop, user accounts, or network involved."""
from copy import deepcopy

def replay(cart, program):
    """Each entry is one turn containing a list of edits. A failed turn keeps prior commits."""
    state = deepcopy(cart)
    if not state or not all(isinstance(k,str) and type(v) is int and 0 <= v <= 999 for k,v in state.items()):
        raise ValueError('invalid starting cart')
    history = []
    for turn, actions in enumerate(program,1):
        if actions == [['undo']]:
            if not history: return 'ask',state,turn
            state = history.pop()
            continue
        draft = state.copy()
        if not isinstance(actions,list) or not actions: return 'ask',state,turn
        if actions == [['keep']]: continue
        if actions == [['clear']]: draft=dict.fromkeys(state,0)
        else:
            for step in actions:
                if not isinstance(step,list) or len(step)!=3: return 'ask',state,turn
                op,item,val = step
                if not isinstance(item,str) or item not in draft: return 'ask',state,turn
                if op=='copy' and isinstance(val,str) and val in draft: new=draft[val]
                elif op=='set' and type(val) is int: new=val
                elif op=='add' and type(val) is int: new=draft[item]+val
                else: return 'ask',state,turn
                if not 0<=new<=999: return 'ask',state,turn
                draft[item]=new
        history.append(state)
        state=draft
    return 'ok',state,None

if __name__=='__main__':
    c={'T':2,'C':3}
    cases=[
      ([[['add','C',-1]]],('ok',{'T':2,'C':2},None)),
      ([[['set','C',1]]],('ok',{'T':2,'C':1},None)),
      ([[['set','T',1]],[['copy','C','T']]],('ok',{'T':1,'C':1},None)),
      ([[['set','T',4]],[['set','C',5]],[['undo']]],('ok',{'T':4,'C':3},None)),
      ([[['add','T',1],['add','C',-4]]],('ask',c,1)),
      ([[['set','X',2]]],('ask',c,1)),
      ([[['undo']]],('ask',c,1)),
      ([[['clear']],[['undo']]],('ok',c,None)),
      ([[['keep']]],('ok',c,None)),
      ([[['ask']]],('ask',c,1)),
      ([[['add','T',True]]],('ask',c,1)),
      ([[['set','T',1]],[['ask']]],('ask',{'T':1,'C':3},2))]
    for p,e in cases:
        assert replay(c,p)==e and c=={'T':2,'C':3}
    print(len(cases),'replay tests passed')
