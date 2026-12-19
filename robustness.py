"""Score exact pair consistency across all six permutations, with scenario-level counts."""
from evaluate import load_rows,inspect_result
from collections import defaultdict
import sys
rows=load_rows('data/fresh.jsonl')
for name in sys.argv[1:] or ['hosted','rules','grounded']:
    groups=defaultdict(list)
    for row,p in zip(rows,load_rows(f'results/{name}-fresh.jsonl'),strict=True):
        assert row['prompt']==p['prompt'] and row['pair']==p['pair']
        groups[row['pair'].rsplit('-',1)[0]].append(inspect_result(row,p['output']))
    assert len(groups)==34 and all(len(g)==12 for g in groups.values())
    m=[x for g in groups.values() for x in g]
    print(name,dict(states=sum(x['state'] for x in m),
        perfect_scenarios=sum(all(x['state'] for x in g) for g in groups.values()),
        invalid=sum(not x['valid'] for x in m),
        wrong_ask=sum(x['ask'] and not x['state'] for x in m),
        wrong_accepted=sum(x['valid'] and not x['ask'] and not x['state'] for x in m),
        collateral=sum(x['collateral'] for x in m)))
