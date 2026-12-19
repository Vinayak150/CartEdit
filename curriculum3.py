"""V3 adds clause-order repair, absent near matches and quantity/copy contrasts."""
from generate import LANG, RULE, ROOT, ITEMS, replay
from repair import make
from evaluate import load_rows, inspect_result
import random, csv, json
from itertools import permutations

# Each row gives a product modifier and instructions for the same edit types.
forms=[
 ('organic','take out X','leave X untouched','reduce X by N','leave exactly N of X','give X the same count as Y',' then '),
 ('देसी','X हटा दो','X मत हटाओ','X में से N कम करो','X सिर्फ N रखो','X की गिनती Y जितनी करो',', फिर '),
 ('देशी','X काढून टाका','X काढू नका','X मधून N कमी करा','X फक्त N ठेवा','X ची संख्या Y इतकी करा',', मग '),
 ('desi','X hata do','X mat hatao','X mein se N kam karo','X sirf N rakho','X ki ginti Y jitni karo',', phir '),
 ('deshi','X kadhun taka','X kadhu naka','X madhun N kami kara','X fakt N theva','X chi sankhya Y itki kara',', mag ')]
def build():
    rng=random.Random(7214)
    rows=load_rows(ROOT/'curriculum.jsonl')+make(False)
    for i in range(200):
        lang=i%5
        modifier,drop,protect,less,total,copy,join=forms[lang]
        a,b,c=[s.split('/')[lang if i%3 else 0] for s in rng.sample(ITEMS[0].split(),3)]
        near=modifier+' '+a
        missing=modifier+' '+b
        kind=i//5%4
        n=rng.randint(1,4)
        initial=dict(zip([a,near,b],rng.sample(range(9,24),3)))
        for j,order in enumerate(permutations(initial)):
            labels=dict(zip(order,'ABC'))
            cart={labels[k]:initial[k] for k in order}
            def render(template,x,y=b):
                return template.replace('X',x).replace('Y',y).replace('N',str(n))
            x,y=labels[a],labels[near]
            if kind==0:
                options=[(render(drop,p),[['ask']] if p==missing else [['set',x,0]]) for p in (a,missing)]
            elif kind==1:
                options=[(render(less,a),[['add',x,-n]]),(render(total,a),[['set',x,n]])]
            elif kind==2:
                options=[(render(copy,p,q),[['copy',labels[p],labels[q]]]) for p,q in [(a,near),(near,a)]]
            else:
                options=[(join.join([render(protect,q),render(drop,p)][::1 if (i//20)%2 else -1]),[['set',labels[p],0]]) for p,q in [(a,near),(near,a)]]
            for msg,ops in options:
                prompt=RULE+'\nCart: '+', '.join(f'{labels[k]}={k} ({initial[k]})' for k in order)+'\nCustomer: '+msg
                status,final,_=replay(cart,[ops])
                rows.append(dict(prompt=prompt,completion=json.dumps([ops],separators=(',',':')),cart=cart,lang=LANG[lang],pair=f'v3-{i}-{j}',kind=['absent','quantity','direction','preserve'][kind],status=status,final=final))
    assert len(rows)==8000
    blocked={r['prompt'] for s in ['test','dev','order','fresh','challenge','stress'] for r in load_rows(ROOT/(s+'.jsonl'))}
    for r in rows:
        assert r['prompt'] not in blocked and inspect_result(r,r['completion'])['state'],r['pair']
        blocked.add(r['prompt'])
    rng.shuffle(rows)
    (ROOT/'v3.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    with (ROOT/'CartEditV3.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,['prompt','completion'],extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),'verified unique prompts')
if __name__=='__main__':build()
