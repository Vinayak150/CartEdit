"""Run paired inference on batches containing at least one normalized request."""
import json,re,sys
from pathlib import Path
from mlx_lm import load,batch_generate
from evaluate import load_rows,summarize
from numerals import canonical
model,tok=load(sys.argv[1])
def infer(prompts):
    tokens=[tok.apply_chat_template([dict(role='user',content=p)],tokenize=True,enable_thinking=False,add_generation_prompt=True) for p in prompts]
    return batch_generate(model,tok,tokens,max_tokens=64,verbose=False).texts
for split in ['blind','fresh','test','stress','challenge','order','dev']:
    rows=load_rows('data/'+split+'.jsonl')
    preds=load_rows('results/hosted4-'+split+'.jsonl')
    changed=0
    for i in range(0,len(rows),4):
        batch=preds[i:i+4]
        prompts=[]
        for p in batch:
            cart,msg=p['prompt'].rsplit('Customer: ',1)
            names=re.findall(r'[ABC]=(.*?) \(\d+\)',cart)
            assert len(names)==3
            prompts.append(cart+'Customer: '+canonical(names,msg))
        if any(a!=b['prompt'] for a,b in zip(prompts,batch)):
            for p,q,o in zip(batch,prompts,infer(prompts),strict=True):
                if q!=p['prompt']:
                    p.update(model_input=q,output=o)
                    changed+=1
    d=summarize(rows,preds)
    print(split,changed,d['overall'],flush=True)
    if changed:
        dest=Path('results')/('numerals-'+split)
        dest.with_suffix('.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in preds))
        dest.with_suffix('.metrics.json').write_text(json.dumps(d,indent=2)+'\n')
