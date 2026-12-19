"""Post-benchmark intervention. Train on clause permutations, then test on separate phrasings."""
from generate import RULE,ROOT,ITEMS,LANG,replay
import random,json,sys,csv
from pathlib import Path
from evaluate import load_rows,inspect_result

# Each row contains a remove clause, a preserve clause and a connector.
clauses=[
('remove X|drop X|skip X|delete X','keep Y|leave Y alone|retain Y|keep Y unchanged',' but | and |, '),
('X हटाओ|X निकाल दो|X मत भेजना','Y रखो|Y रखना|Y रहने दो',' लेकिन | और |, '),
('X नको|X काढा|X रद्द करा','Y ठेवा|Y हवे|Y राहू द्या',' पण | आणि |, '),
('X hatao|X nikaal do|X nahi chahiye','Y rakho|Y rehne do|Y rakhna',' lekin | aur |, '),
('X nako|X kadha|X radd kara','Y theva|Y hava|Y rahu dya',' pan | ani |, ')]
fresh=[
('please exclude X','still include Y',' then '),
('X को सूची से निकालिए','Y को मत हटाइए',' मगर '),
('X यादीतून वगळा','Y बदलू नका',' मात्र '),
('X ko list se nikaliye','Y ko mat hatana',' magar '),
('X list madhun vagla','Y badlu naka',' matra ')]
catalog='walnuts/अखरोट/अक्रोड/akhrot/akrod peas/मटर/वाटाणे/matar/vatane raisins/किशमिश/मनुका/kishmish/manuka grapes/अंगूर/द्राक्षे/angoor/drakshe'
def make(probe):
    rng=random.Random(851 if probe else 852)
    rows=[]
    for i in range(100 if probe else 400):
        li=i%5
        products=(catalog if probe else ITEMS[0]).split()
        names=[s.split('/')[li if i%4 else 0] for s in rng.sample(products,3)]
        labels=dict(zip('ABC',names))
        cart=dict(zip('ABC',rng.sample(range(1,14),3)))
        a,b=rng.sample('ABC',2)
        remove,keep,join=[rng.choice(t.split('|')) for t in (fresh if probe else clauses)[li]]
        order=rng.randrange(2)
        frame=join.join([remove,keep][::(-1 if order else 1)])
        for x,y in [(a,b),(b,a)]:
            msg=frame.replace('X',labels[x]).replace('Y',labels[y])
            prompt=RULE+'\nCart: '+', '.join(f'{key}={label} ({cart[key]})' for key,label in labels.items())+'\nCustomer: '+msg
            p=[[['set',x,0]]]
            status,final,_=replay(cart,p)
            rows.append(dict(prompt=prompt,completion=json.dumps(p,separators=(',',':')),cart=cart,lang=LANG[li],pair=f'order-{probe}-{i}',kind='keep-first' if order else 'remove-first',status=status,final=final))
    return rows

if __name__=='__main__':
    extra=make(False)
    probe=make(True)
    original=load_rows(ROOT/'curriculum.jsonl')
    seen={r['prompt'] for s in ['curriculum','test','dev','stress','challenge'] for r in load_rows(ROOT/(s+'.jsonl'))}
    for r in extra+probe:
        assert r['prompt'] not in seen and inspect_result(r,r['completion'])['state']
        seen.add(r['prompt'])
    rng=random.Random(991)
    pairs=sorted(set(r['pair'] for r in original))
    keep=set(rng.sample(pairs,400))
    train=extra+[r for r in original if r['pair'] in keep]
    rng.shuffle(train)
    for split,rows in [('repair',train),('order',probe)]:
        (ROOT/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
        print(split,len(rows))
    with (ROOT/'CartEditRepair.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,['prompt','completion'],extrasaction='ignore',lineterminator='\n')
        w.writeheader()
        w.writerows(train)
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    for dest,rows in [('train',train),('valid',load_rows(ROOT/'dev.jsonl'))]:
        with (out/(dest+'.jsonl')).open('w') as f:
            for r in rows:
                print(json.dumps({'messages':[{'role':'user','content':r['prompt']},{'role':'assistant','content':r['completion']}]},ensure_ascii=False),file=f)
