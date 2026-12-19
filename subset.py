"""One-eighth curriculum control with intact pairs and matching strata."""
import csv,random
from collections import defaultdict
from evaluate import load_rows

rng=random.Random(19)
strata=defaultdict(set)
rows=load_rows('data/curriculum.jsonl')
for row in rows:
    strata[row['lang'],row['kind']].add(row['pair'])
selected=set()
for key,pairs in sorted(strata.items()):
    assert len(pairs)%8==0
    selected.update(rng.sample(sorted(pairs),len(pairs)//8))
subset=[row for row in rows if row['pair'] in selected]
assert len(selected)==300 and len(subset)==600
with open('data/CartEditMini.csv','w',newline='') as f:
    w=csv.DictWriter(f,['prompt','completion'],extrasaction='ignore',lineterminator='\n')
    w.writeheader()
    w.writerows(subset)
