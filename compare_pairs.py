"""Paired bootstrap on complete contrast groups. Permutations stay together."""
import sys,random
from collections import defaultdict
from evaluate import inspect_result,load_rows

def compare(split,a,b):
    data=load_rows('data/'+split+'.jsonl')
    groups=defaultdict(list)
    for r,x,y in zip(data,*[load_rows(f'results/{m}-{split}.jsonl') for m in (a,b)],strict=True):
        assert r['prompt']==x['prompt']==y['prompt']
        g=r['pair'].rsplit('-',1)[0] if split in ('fresh','blind') else r['pair']
        groups[g].append(tuple(inspect_result(r,p['output'])['state'] for p in (x,y)))
    assert all(len(v)==(12 if split in ('fresh','blind') else 2) for v in groups.values())
    diffs=[sum(right-left for left,right in v)/len(v) for v in groups.values()]
    rng=random.Random(84)
    boot=sorted(sum(rng.choices(diffs,k=len(diffs)))/len(diffs) for _ in range(10000))
    print(split,a,'to',b,len(groups),'groups',*[round(100*x,2) for x in (sum(diffs)/len(diffs),boot[250],boot[9749])])
if __name__=='__main__':compare(*sys.argv[1:])
