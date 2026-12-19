"""Measure the effect of product confirmation and contextual undo on frozen 4B proposals."""
import json,re
from pathlib import Path
from evaluate import load_rows,inspect_result
from grounded import grounded
from serve import preview

report={}
for split in ['test','blind','fresh','order','stress','challenge','dev']:
    tally=dict(cases=0,changed=0,fixed=0,regressed=0,before_correct=0,after_correct=0,before_collateral=0,after_collateral=0)
    changes=[]
    for row,p in zip(load_rows(f'data/{split}.jsonl'),load_rows(f'results/hosted4-{split}.jsonl'),strict=True):
        assert row['prompt']==p['prompt']
        cart,msg=p['prompt'].split('\nCart: ')[1].split('\nCustomer: ')
        items=re.findall(r'[ABC]=(.*?) \((\d+)\)',cart)
        args=([k for k,v in items],[int(v) for k,v in items],msg,p['output'])
        old=grounded(*args)[0]
        new=preview(*args)['program']
        a,b=[inspect_result(row,json.dumps(x)) for x in (old,new)]
        tally['cases']+=1
        for prefix,result in [('before',a),('after',b)]:
            tally[prefix+'_correct']+=result['state']
            tally[prefix+'_collateral']+=result['collateral']
        if old!=new:
            tally['changed']+=1
            tally['fixed']+=b['state'] and not a['state']
            tally['regressed']+=a['state'] and not b['state']
            changes.append(dict(pair=p['pair'],message=msg,before=old,after=new))
    report[split]=dict(tally=tally,changes=changes)
    print(split,*tally.values())
Path('results/product-confirmation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
