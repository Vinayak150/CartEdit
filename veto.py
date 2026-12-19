"""A second adapter can request clarification, but cannot propose a different edit."""
import json,sys
from pathlib import Path
from evaluate import load_rows,summarize
from replay import replay

def combine(cart,turns,primary,reviewer):
    def asks(raw):
        try:
            p=json.loads(raw)
            return isinstance(p,list) and len(p)==turns and p[-1]==[['ask']]
        except (TypeError,ValueError,IndexError,RecursionError):
            return False
    if asks(reviewer) and not asks(primary):
        if turns==1:
            return '[[["ask"]]]'
        try:
            a,b=json.loads(primary),json.loads(reviewer)
            if isinstance(a,list) and len(a)==turns and a[:-1]==b[:-1] and replay(cart,a[:-1])[0]=='ok':
                return reviewer
        except (ValueError,TypeError,IndexError,RecursionError):
            pass
    return primary

if __name__=='__main__':
    for split in sys.argv[1:]:
        rows=load_rows(f'data/{split}.jsonl')
        runs=[load_rows(f'results/{m}-{split}.jsonl') for m in ('hosted4','v3')]
        predictions=[]
        for r,a,b in zip(rows,*runs,strict=True):
            assert r['prompt']==a['prompt']==b['prompt']
            turns=1+r['prompt'].split('Customer: ')[-1].count('/')
            output=combine(r['cart'],turns,a['output'],b['output'])
            predictions.append(dict(prompt=r['prompt'],pair=r['pair'],output=output,veto=output!=a['output']))
        dst=Path('results')/('veto-'+split)
        dst.with_suffix('.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in predictions))
        d=summarize(rows,predictions)
        dst.with_suffix('.metrics.json').write_text(json.dumps(d,indent=2)+'\n')
        print(split,d['overall'],sum(p['veto'] for p in predictions))
