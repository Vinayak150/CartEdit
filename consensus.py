"""Selective preview. Never change model-only benchmark scores."""
import json,sys
from pathlib import Path
from evaluate import load_rows,inspect_result

def check(r,model,control):
    m=inspect_result(r,model)
    if not m['valid']: return 'invalid'
    if m['ask']:return 'clarify'
    if not inspect_result(r,control)['valid'] or json.loads(model)!=json.loads(control):return 'review'
    return 'agree'
def report(split,file):
    rows=load_rows('data/'+split+'.jsonl')
    neural=load_rows('results/'+file+'.jsonl')
    retrieval=load_rows('results/retrieval-'+split+'.jsonl')
    groups={}
    for r,n,b in zip(rows,neural,retrieval,strict=True):
        assert r['prompt']==n['prompt']==b['prompt']
        outcome=check(r,n['output'],b['output'])
        group=groups.setdefault(outcome,dict(n=0,correct_state=0,collateral=0))
        m=inspect_result(r,n['output'])
        group['n']+=1
        group['correct_state']+=int(m['state'])
        group['collateral']+=int(m['collateral'])
    print(split,groups)
    Path('results/'+file+'.agreement.json').write_text(json.dumps(groups,indent=2)+'\n')
if __name__=='__main__':report(*sys.argv[1:])
