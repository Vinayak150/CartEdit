"""Reproduce the CartEdit V2 AutoScientist experiment. Needs adaption==0.21.0."""
import argparse
import csv
import json
import os
import uuid
from pathlib import Path
from adaption import Adaption

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['upload','train','status','download'])
    parser.add_argument('--state',type=Path,default=Path('checkpoints/adaption'))
    parser.add_argument('--recipe',choices=['v2','v3','hosted4'],default='v2')
    args=parser.parse_args()
    v3=args.recipe=='v3'
    size='4B' if args.recipe=='hosted4' else '2B'
    expected=8000 if v3 else 4800
    state=args.state
    state.mkdir(exist_ok=True,parents=True)
    marker=state/'recipe.txt'
    if marker.exists() and marker.read_text()!=args.recipe: raise SystemExit('Use a separate state directory per recipe.')
    if args.recipe!='v2' and not marker.exists() and (state/'dataset.txt').exists(): raise SystemExit('Existing V2 state.')
    marker.write_text(args.recipe)
    client=Adaption()
    dataset=state/'dataset.txt'
    run=state/'experiment.txt'
    if args.action=='upload':
        if dataset.exists():raise SystemExit('This state directory already has a dataset.')
        path=Path('data/CartEditV3.csv' if v3 else 'data/CartEditV2.csv')
        with path.open(newline='') as f:
            raw=list(csv.DictReader(f))
        rows=[json.loads(line) for line in Path('data/v3.jsonl' if v3 else 'data/curriculum.jsonl').read_text().splitlines()]
        assert len(raw)==len(rows)==expected
        assert all(a=={k:b[k] for k in ('prompt','completion')} for a,b in zip(raw,rows))
        response=client.datasets.upload_file(path,name='CartEdit verified V3 raw' if v3 else 'CartEdit verified V2 raw',processing_mode='raw',
                                              column_mapping={'prompt':'prompt','completion':'completion'})
        dataset.write_text(response.dataset_id)
        print(client.datasets.wait_for_completion(response.dataset_id).status)
        return
    if args.action=='train':
        if run.exists():raise SystemExit('This state directory already has a run.')
        did=dataset.read_text().strip()
        ds=client.datasets.get_status(did)
        if ds.status!='succeeded' or ds.row_count!=expected:raise SystemExit('Check processing and row count.')
        req=state/'request.txt'
        if not req.exists():req.write_text(str(uuid.uuid4()))
        kwargs={}
        if os.getenv('ADAPTION_VOUCHER'):kwargs['voucher']=os.environ['ADAPTION_VOUCHER']
        result=client.autoscientist.create(dataset_id=did,model='Qwen/Qwen3.5-'+size,
            training_method='instruction',max_iterations=2,target_win_rate=0.90 if v3 else 0.85,
            idempotency_key=req.read_text(),hyperparams=dict(training_type='lora',
                lora_r=16,lora_alpha=32,n_epochs=2 if v3 else 1,learning_rate=0.00005,train_on_inputs=False,
                lr_scheduler_type='cosine',warmup_ratio=0.03,max_grad_norm=1.0),**kwargs)
        run.write_text(result.id)
        print(result.status)
        return
    rid=run.read_text().strip()
    result=client.autoscientist.get(rid)
    print(result.status,result.iterations_completed,result.best_win_rate,result.download_available)
    if args.action=='download':
        if result.status!='succeeded' or not result.download_available:raise SystemExit('Checkpoint unavailable.')
        with client.autoscientist.with_streaming_response.download(rid,timeout=480) as response:
            response.stream_to_file(state/'best-checkpoint.tgz')
if __name__=='__main__':main()
