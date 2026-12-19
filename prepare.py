import sys,json
from pathlib import Path
from evaluate import load_rows
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
for dest,src in [('train','curriculum'),('valid','dev')]:
    with (out/(dest+'.jsonl')).open('w') as f:
        for r in load_rows('data/'+src+'.jsonl'):
            print(json.dumps({'messages':[{'role':'user','content':r['prompt']},{'role':'assistant','content':r['completion']}]},ensure_ascii=False),file=f)
