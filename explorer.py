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

scale='--scale' in sys.argv
v3=scale or '--v3' in sys.argv
preview='--preview' in sys.argv
hosted=v3 or preview or '--hosted' in sys.argv
model='hosted' if hosted else 'merged'
pairs={}
splits=['test','challenge','stress']
if preview or v3:splits+=['fresh','order']
if v3:splits.append('blind')
for split in splits:
    rows=load_rows(f'data/{split}.jsonl')
    runs=[load_rows(f'results/{name}-{split}.jsonl') for name in (('hosted4','v3','hosted') if scale else ('v3','hosted','v3-grounded') if v3 else ('grounded',model,'rules') if preview else (model,'retrieval'))]
    for row,a,b,*extra in zip(rows,*runs,strict=True):
        assert row['prompt']==a['prompt']==b['prompt']
        cart,msg=row['prompt'].split('\n')[-2:]
        entry=[msg.removeprefix('Customer: '),cart.removeprefix('Cart: ')]
        entry.extend(result(row,raw) for raw in [row['completion'],a['output'],b['output']])
        if preview or v3:
            assert extra[0]['prompt']==row['prompt']
            entry.append(result(row,extra[0]['output']))
            checked=extra[0] if v3 else a
            if not scale:entry[5 if v3 else 3][0]+=' · '+' → '.join(checked['trace'])
        assert entry[2][2]
        pairs.setdefault(split+'-'+row['pair'].removeprefix(split+'-'),[]).append(entry)
assert len(pairs)==(894 if v3 else 774 if preview else 470) and all(len(v)==2 for v in pairs.values())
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
if v3:
    page=(page.replace('One small change in wording','Did training fix both orders?')
          .replace('the model gets','V3 gets')
          .replace('These are saved predictions from the merged AutoScientist adapter on synthetic examples.', 'Compare raw V3 with raw V2 and the checked V3 preview. The post-training probe contains 20 synthetic scenarios repeated in six item orders. Earlier sets guided development.')
          .replace('<option value="challenge">','<option value="blind">Post-training probe</option><option value="fresh">Earlier probe</option><option value="order">Clause order</option><option value="challenge">')
          .replace('Retrieval wins</option>', 'V2 wins</option><option>V3 wins</option><option>Preview fixes</option><option>Preview regressions</option>')
          .replace('score(4)>s]', 'score(4)>s,s>score(4),score(5)>s,s>score(5)]')
          .replace("'CartEdit','Retrieval'", "'Raw V3','Raw V2','Preview'"))
if scale:
    page=(page.replace('2B · AutoScientist','4B · AutoScientist')
          .replace('Did training fix both orders?', 'Which model got both orders right?')
          .replace('V3 gets','4B gets')
          .replace('Compare raw V3 with raw V2 and the checked V3 preview.', 'Compare three raw AutoScientist outputs without rules. 4B and 2B V2 use the same examples. 2B V3 uses additional contrast training.')
          .replace('V2 wins</option><option>V3 wins</option><option>Preview fixes</option><option>Preview regressions', 'V3 beats 4B</option><option>4B beats V3</option><option>V2 beats 4B</option><option>4B beats V2')
          .replace("'Raw V3','Raw V2','Preview'", "'4B','2B V3','2B V2'"))
Path('scale-explorer.html' if scale else 'v3-explorer.html' if v3 else 'grounded-explorer.html' if preview else 'hosted-explorer.html' if hosted else 'explorer.html').write_text(page.replace('PAIR_DATA',json.dumps(pairs,ensure_ascii=False).replace('<',r'\u003c')))
