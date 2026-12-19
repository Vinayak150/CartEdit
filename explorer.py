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

preview='--preview' in sys.argv
hosted=preview or '--hosted' in sys.argv
model='hosted' if hosted else 'merged'
pairs={}
for split in (['fresh','order'] if preview else [])+['test','challenge','stress']:
    rows=load_rows(f'data/{split}.jsonl')
    runs=[load_rows(f'results/{name}-{split}.jsonl') for name in (('grounded',model,'rules') if preview else (model,'retrieval'))]
    for row,a,b,*extra in zip(rows,*runs,strict=True):
        assert row['prompt']==a['prompt']==b['prompt']
        cart,msg=row['prompt'].split('\n')[-2:]
        entry=[msg.removeprefix('Customer: '),cart.removeprefix('Cart: ')]
        entry.extend(result(row,raw) for raw in [row['completion'],a['output'],b['output']])
        if preview:
            assert extra[0]['prompt']==row['prompt']
            entry.append(result(row,extra[0]['output']))
            entry[3][0]+=' · '+' → '.join(a['trace'])
        assert entry[2][2]
        pairs.setdefault(split+'-'+row['pair'].removeprefix(split+'-'),[]).append(entry)
assert len(pairs)==(774 if preview else 470) and all(len(v)==2 for v in pairs.values())
page=Path('explorer.template').read_text()
if hosted:
    page=page.replace('0.8B','2B · AutoScientist').replace('merged local model','merged AutoScientist adapter')
if preview:
    page=(page.replace('One small change in wording','When should the model be overruled?')
          .replace('the model gets','the preview gets')
          .replace('These are saved predictions from the merged AutoScientist adapter on synthetic examples.', 'Compare the preview with raw 2B output and rules alone. The fresh probe repeats 34 scenarios in six item orders. Other sets informed development. All cases are synthetic.')
          .replace('<option value="test">','<option value="fresh">Fresh probe</option><option value="order">Clause order</option><option value="test">')
          .replace('Retrieval wins</option>', 'Raw model wins</option><option>Preview beats model</option><option>Preview beats rules</option><option>Rules beat preview</option>')
          .replace('score(4)>s]', 'score(4)>s,s>score(4),s>score(5),score(5)>s]')
          .replace("'CartEdit','Retrieval'", "'Preview','Raw 2B','Rules only'"))
Path('grounded-explorer.html' if preview else 'hosted-explorer.html' if hosted else 'explorer.html').write_text(page.replace('PAIR_DATA',json.dumps(pairs,ensure_ascii=False).replace('<',r'\u003c')))
