"""Re-score all complete recorded runs without loading weights."""
from pathlib import Path
from evaluate import summarize,load_rows
import json
for path in sorted(Path('results').glob('*.metrics.json')):
    run=path.name.split('.')[0]
    split=next((s for s in ['blind','fresh','dev','challenge','stress','order','test'] if s in run),'test')
    preds=load_rows(path.with_name(run+'.jsonl'))
    rows=load_rows('data/'+split+'.jsonl')
    if run=='local-dev150':rows=rows[:len(preds)]
    actual=summarize(rows,preds)
    assert actual==json.loads(path.read_text()),run
    print(run,actual['overall']['state'],len(rows))
