"""Compare state outcomes on identical cases, resampling entire contrast pairs."""
import json,random
from collections import defaultdict
from pathlib import Path
from evaluate import load_rows,inspect_result

def compare(left,right):
    cases=load_rows('data/test.jsonl')
    pairs=defaultdict(list)
    for row,a,b in zip(cases,load_rows(f'results/{left}.jsonl'),load_rows(f'results/{right}.jsonl'),strict=True):
        assert row['prompt']==a['prompt']==b['prompt']
        pairs[row['pair']].append(tuple(int(inspect_result(row,p['output'])['state']) for p in [a,b]))
    assert all(len(p)==2 for p in pairs.values())
    delta=[sum(a-b for a,b in p)/2 for p in pairs.values()]
    rng=random.Random(211)
    boots=sorted(sum(rng.choices(delta,k=len(delta)))/len(delta) for _ in range(5000))
    counts={str(i)+str(j):sum(x==(i,j) for p in pairs.values() for x in p) for i in (0,1) for j in (0,1)}
    return dict(left=left,right=right,outcomes=counts,state_difference=sum(delta)/len(delta),pair_bootstrap_95=[boots[125],boots[4874]])
if __name__=='__main__':
    report=[compare('hosted-test',r) for r in ['qwen2b-few-test','retrieval-test','merged-test']]
    report.append(compare('hosted-few-test','qwen2b-few-test'))
    Path('results/paired-comparisons.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
