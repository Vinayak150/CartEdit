"""Greedy independent decoding. Compare identical prompts and executors."""
import json, sys, random, argparse
from collections import Counter,defaultdict
from pathlib import Path
from replay import replay
def load_rows(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines()]
def inspect_result(r,raw):
    try:
        p=json.loads(raw)
        if type(p)!=list or len(p)!=len(json.loads(r['completion'])):raise ValueError()
        for turn in p:
            if type(turn)!=list or not turn:raise ValueError()
            if turn in [[['keep']],[['clear']],[['undo']],[['ask']]]:continue
            for c in turn:
                if type(c)!=list or len(c)!=3:raise ValueError()
                op,x,v=c
                if x not in r['cart'] or not ((op=='copy' and v in r['cart']) or (op in ['set','add'] and type(v)==int)):raise ValueError()
        status,y,stop=replay(r['cart'],p)
        if status=='ask' and (stop!=len(p) or p[-1]!=[['ask']]):raise ValueError()
        return dict(valid=True,exact=p==json.loads(r['completion']),state=(status,y)==(r['status'],r['final']),ask=status=='ask',collateral=any(r['final'][k]==v!=y[k] for k,v in r['cart'].items()))
    except (ValueError,KeyError,TypeError,IndexError,RecursionError):
        return dict(valid=False,exact=False,state=False,ask=False,collateral=False)
def summarize(rows,preds):
    assert len(rows)==len(preds)
    groups=defaultdict(list)
    pairs=defaultdict(list)
    for row,resp in zip(rows,preds):
        assert resp['pair']==row['pair'] and resp['prompt']==row['prompt']
        m=inspect_result(row,resp['output'])
        for k in ['overall',row['lang'],row['kind'],'gold_'+row['status']]:groups[k].append(m)
        pairs[row['pair']].append(m['state'])
    report={k:dict(n=len(ms),**{field:sum(m[field] for m in ms) for field in ms[0]}) for k,ms in groups.items()}
    full=[int(all(v)) for v in pairs.values() if len(v)==2]
    if full:
        rng=random.Random(7)
        by_pair=[sum(v)/2 for v in pairs.values() if len(v)==2]
        boot=sorted(sum(rng.choices(by_pair,k=len(full)))/len(full) for _ in range(3000))
        report['pairs']={'n':len(full),'both':sum(full),'state_pair_bootstrap_95':[boot[75],boot[2924]]}
    return report
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('model');a.add_argument('name')
    a.add_argument('--split',default='test')
    a.add_argument('--limit',type=int,default=0)
    a.add_argument('--adapter')
    a.add_argument('--few',action='store_true')
    a.add_argument('--batch',type=int,default=8)
    args=a.parse_args()
    rows=load_rows('data/'+args.split+'.jsonl')[:args.limit or None]
    file=Path('results')/(args.name+'.jsonl')
    preds=load_rows(file) if file.exists() else []
    if len(preds)<len(rows):
        from mlx_lm import load,batch_generate
        model,tok=load(args.model,adapter_path=args.adapter)
        demos=[]
        if args.few:
            for kind in ['less-total','reference','missing','undo','scope','more-total']:
                r=next(x for x in load_rows('data/train.jsonl') if x['kind']==kind and x['lang']=='en')
                demos.extend([dict(role='user',content=r['prompt']),dict(role='assistant',content=r['completion'])])
        for i in range(len(preds),len(rows),args.batch):
            sub=rows[i:i+args.batch]
            prompts=[tok.apply_chat_template(demos+[dict(role='user',content=r['prompt'])],tokenize=True,enable_thinking=False,add_generation_prompt=True) for r in sub]
            resp=batch_generate(model,tok,prompts,max_tokens=64,verbose=False)
            with file.open('a') as f:
                for r,s in zip(sub,resp.texts,strict=True):
                    d=dict(pair=r['pair'],prompt=r['prompt'],output=s)
                    preds.append(d);print(json.dumps(d,ensure_ascii=False),file=f)
            print(len(preds),repr(resp.texts[0][:80]),flush=True)
    result=summarize(rows,preds)
    file.with_suffix('.metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['overall'])
