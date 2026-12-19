"""Independently check all example pairs, CSV roundtrip, and partitions."""
import re,json,hashlib,csv
from collections import Counter,defaultdict
from evaluate import load_rows,inspect_result
from generate import ROOT
from replay import replay

def audit(name):
    path=ROOT/(name+'.jsonl')
    rows=load_rows(path)
    stats=Counter()
    scripts=Counter()
    pairs=defaultdict(set)
    prompts=set()
    for r in rows:
        prompt=r['prompt']
        assert prompt not in prompts
        prompts.add(prompt)
        p=json.loads(r['completion'])
        msg=prompt.split('\nCustomer: ')[1]
        assert len(p)==len(msg.split(' / '))
        assert inspect_result(r,r['completion'])['state']
        assert replay(r['cart'],p)[:2]==(r['status'],r['final'])
        cart={k:int(n) for k,n in re.findall(r'([ABC])=[^ ,]+ \((\d+)\)',prompt)}
        assert cart==r['cart']
        scripts[('D' if re.search('[\u0900-\u097F]',msg) else '')+('L' if re.search('[A-Za-z]',msg) else '')]+=1
        stats[f'{len(p)}-turn/{p[0][0][0]}']+=1
        pairs[r['pair']].add((r['status'],tuple(r['final'].items())))
    assert len(rows)==len(pairs)*2 and all(len(s)==2 for s in pairs.values())
    if name in ('train','curriculum'):
        with (ROOT/('CartEdit.csv' if name=='train' else 'CartEditV2.csv')).open(newline='') as f:
            for a,b in zip(csv.DictReader(f),rows,strict=True):
                assert a=={k:b[k] for k in ['prompt','completion']}
    return prompts,dict(n=len(rows),pairs=len(pairs),scripts=scripts,first_edit=stats,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
    result={}
    partition={}
    for name in ['train','curriculum','dev','test','challenge']:
        partition[name],result[name]=audit(name)
    assert partition['train'] < partition['curriculum']
    assert sum(len(partition[x]) for x in ['curriculum','dev','test','challenge'])==len(set.union(*partition.values()))
    print(json.dumps(result,indent=2,sort_keys=True))
