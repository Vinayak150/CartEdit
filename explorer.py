"""Build a portable paired failure browser from frozen predictions."""
import json,sys
from pathlib import Path
from evaluate import load_rows, inspect_result
from replay import replay

def result(row,raw):
    m=inspect_result(row,raw)
    if not m['valid']:return [raw,'Invalid',False,False]
    status,counts,_=replay(row['cart'],json.loads(raw))
    return [raw,' / '.join(map(str,counts.values()))+' · '+status,m['state'],m['collateral']]

hosted='--hosted' in sys.argv
model='hosted' if hosted else 'merged'
pairs={}
for split in ('test','challenge','stress'):
    rows=load_rows(f'data/{split}.jsonl')
    runs=[load_rows(f'results/{name}-{split}.jsonl') for name in (model,'retrieval')]
    for row,a,b in zip(rows,*runs,strict=True):
        assert row['prompt']==a['prompt']==b['prompt']
        cart,msg=row['prompt'].split('\n')[-2:]
        entry=[msg.removeprefix('Customer: '),cart.removeprefix('Cart: ')]
        entry.extend(result(row,raw) for raw in [row['completion'],a['output'],b['output']])
        assert entry[2][2]
        pairs.setdefault(row['pair'],[]).append(entry)
assert len(pairs)==470 and all(len(v)==2 for v in pairs.values())
page=Path('explorer.template').read_text()
if hosted:
    page=page.replace('0.8B','2B · AutoScientist').replace('merged local model','merged AutoScientist adapter')
Path('hosted-explorer.html' if hosted else 'explorer.html').write_text(page.replace('PAIR_DATA',json.dumps(pairs,ensure_ascii=False).replace('<',r'\u003c')))
