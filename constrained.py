"""Constrain greedy model decoding to executable programs grounded in item and number mentions."""
import json,re,sys
from pathlib import Path
from grounded import extract
from replay import replay
from evaluate import load_rows, summarize

def candidates(prompt):
    cart,text=prompt.split('\nCart: ')[1].split('\nCustomer: ')
    items=re.findall(r'[ABC]=(.*?) \((\d+)\)',cart)
    names=[n for n,v in items]
    counts=dict(zip('ABC',[int(v) for n,v in items]))
    programs=[[]]
    turns=text.split('/')
    history=set()
    for i,turn in enumerate(turns):
        refs,words=extract(names,turn,True)
        nums={int(w) for w in words if w.isdecimal() and int(w)<=999}
        options=[['keep']]
        if i==len(turns)-1: options.append(['ask'])
        if not refs and not nums:
            options.append(['clear'])
            if i:options.append(['undo'])
        for x in sorted(set(refs)):
            if not nums:
                options.append(['set',x,0])
                for y in sorted((history|set(refs))-{x}):options.append(['copy',x,y])
            for n in sorted(nums):
                options.extend([['set',x,n],['add',x,n],['add',x,-n]])
        history.update(refs)
        programs=[p+[ [op] ] for p in programs for op in options if op==['ask'] or replay(counts,p+[[op]])[0]=='ok']
    return sorted({json.dumps(p,separators=(',',':')) for p in programs})

def mask(tokenizer,programs):
    import mlx.core as mx
    node={}
    eos=tokenizer.eos_token_id
    for program in programs:
        branch=node
        for t in tokenizer.encode(program,add_special_tokens=False)+[eos]:
            branch=branch.setdefault(t,{})
    started=False
    def process(context,logits):
        nonlocal node,started
        if started:node=node.get(context.reshape(-1)[-1].item(),{})
        started=True
        idx=mx.array(list(node) or [eos])
        allowed=mx.full(logits.shape,-float('inf'),dtype=logits.dtype)
        allowed[:,idx]=logits[:,idx]
        return allowed
    return process

def run(path,name,split):
    from mlx_lm import load
    from mlx_lm.generate import BatchGenerator
    rows=load_rows('data/'+split+'.jsonl')
    file=Path(f'results/{name}-{split}.jsonl')
    preds=load_rows(file) if file.exists() else []
    model,tok=load(path)
    for i in range(len(preds),len(rows),8):
        batch=rows[i:i+8]
        choices=[candidates(r['prompt']) for r in batch]
        prompts=[tok.apply_chat_template([dict(role='user',content=r['prompt'])],tokenize=True,enable_thinking=False,add_generation_prompt=True) for r in batch]
        gen=BatchGenerator(model,stop_tokens=[[t] for t in tok.eos_token_ids])
        ids=gen.insert(prompts,[64]*len(batch),logits_processors=[[mask(tok,c)] for c in choices])
        tokens={k:[] for k in ids}
        while responses:=gen.next_generated():
            for r in responses:
                if r.finish_reason!='stop':tokens[r.uid].append(r.token)
        gen.close()
        with file.open('a') as out:
            for r,k,c in zip(batch,ids,choices,strict=True):
                text=tok.decode(tokens[k])
                assert text in c,text
                preds.append(dict(pair=r['pair'],prompt=r['prompt'],output=text,choices=len(c)))
                print(json.dumps(preds[-1],ensure_ascii=False),file=out)
        print(len(preds),flush=True)
    report=summarize(rows,preds)
    file.with_suffix('.metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['overall'])
if __name__=='__main__':run(*sys.argv[1:])
