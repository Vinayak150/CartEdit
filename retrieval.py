"""A transparent nearest-template control. Fit only on curriculum.jsonl."""
import collections,json,re,sys,unicodedata
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.neighbors import NearestNeighbors
from evaluate import load_rows,summarize
def parse(prompt):
    info,msg=prompt.split('\nCart: ')[1].split('\nCustomer: ')
    return {w.casefold():k for k,w in re.findall(r'([ABC])=(.*?) \(\d+\)',info)},msg.split(' / ')
def abstract(turn,items,previous):
    text=unicodedata.normalize('NFKC',turn).casefold()
    ids=[];numbers=[]
    def substitute(m):
        w=m.group()
        if w.isdecimal():
            numbers.append(int(w));return ' NUM '
        ids.append(items[w]);return ' SKU '
    pattern=r'(?<!\w)(?:'+'|'.join(re.escape(w) for w in sorted(items,key=len,reverse=True))+r'|\d+)(?!\w)'
    text=re.sub(pattern,substitute,text)
    return ' '.join(text.split()),ids,numbers
def encode(step,ids,nums,prior):
    cmd=step[0]
    if len(cmd)==1:return tuple(cmd)
    op,x,v=cmd
    dest=ids.index(x)
    if op=='copy':return op,dest,ids.index(v) if v in ids else 'last'
    if op=='set' and v==0:return op,dest,0
    assert nums==[abs(v)]
    return op,dest,1 if v>0 else -1
class Retriever:
    def __init__(self,training):
        votes=collections.defaultdict(collections.Counter)
        for r in training:
            items,turns=parse(r['prompt'])
            prior=None
            for turn,step in zip(turns,json.loads(r['completion']),strict=True):
                text,ids,ns=abstract(turn,items,prior)
                code=encode(step,ids,ns,prior)
                votes[text][code]+=1
                if len(step[0])>1:prior=step[0][1]
        self.keys=sorted(votes)
        self.codes=[votes[k].most_common(1)[0][0] for k in self.keys]
        self.vec=FeatureUnion([('chars',TfidfVectorizer(analyzer='char_wb',ngram_range=(2,5))),('words',TfidfVectorizer(token_pattern=r'[^\s]+',ngram_range=(1,2)))])
        self.X=self.vec.fit_transform(self.keys)
    def predict(self,prompt):
        items,turns=parse(prompt)
        previous=None;out=[];scores=[]
        for turn in turns:
            text,ids,nums=abstract(turn,items,previous)
            s=(self.vec.transform([text])@self.X.T).toarray()[0]/2
            compatible=[i for i,k in enumerate(self.keys) if (k.count('SKU'),k.count('NUM'))==(len(ids),len(nums))]
            if not compatible:return '[]',0
            i=max(compatible,key=s.__getitem__)
            scores.append(float(s[i]))
            code=self.codes[i]
            if len(code)==1:cmd=list(code)
            else:
                op,dest,val=code
                if op=='copy':v=previous if val=='last' else ids[val]
                else:v=nums[0]*val if val else 0
                cmd=[op,ids[dest],v]
                previous=ids[dest]
            out.append([cmd])
        return json.dumps(out,separators=(',',':')),min(scores)
if __name__=='__main__':
    model=Retriever(load_rows('data/curriculum.jsonl'))
    print(len(model.keys),'normalized patterns')
    for name in sys.argv[1:]:
        rows=load_rows('data/'+name+'.jsonl')
        preds=[]
        for r in rows:
            out,score=model.predict(r['prompt'])
            preds.append(dict(prompt=r['prompt'],pair=r['pair'],output=out,similarity=score))
        f=Path(f'results/retrieval-{name}.jsonl')
        f.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in preds))
        metrics=summarize(rows,preds)
        f.with_suffix('.metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
        print(name,metrics['overall'])
