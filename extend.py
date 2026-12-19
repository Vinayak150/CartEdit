"""Second curriculum, prompted by Visualize's all-set first-turn finding."""
from generate import ROOT, RULE, LANG, ITEMS, replay, random, json, csv, hashlib
from collections import Counter
TURNS={
 'plus':['add N more X','X में N और डालो','X अजून N टाका','X mein N aur jodo','X ajun N vadhva'],
 'minus':['take N away from X','X से N कम करो','X मधून N काढा','X N kam karo','X N kami kara'],
 'set':['make X exactly N','X कुल N करो','X एकूण N ठेवा','X total N rakho','X ekun N kara'],
 'match':['match X to Y','X भी Y जितना करो','X पण Y एवढे ठेवा','X bhi Y ke barabar','X pan Y evdhe kara'],
 'keep':['leave X as it is','X मत बदलना','X तसेच ठेवा','X ko mat badalna','X tasach theva'],
 'undo':['undo the last edit','पिछला बदलाव वापस लो','मागचा बदल रद्द करा','last change undo karo','shevatcha badal mage ghya'],
 'clear':['empty the whole cart','पूरा कार्ट खाली करो','संपूर्ण ऑर्डर रद्द करा','poora order cancel karo','sagla order cancel kara'],
 'drop':['remove X','X निकालो','X नको','X hata do','X kadha'],
 'ask':['increase one of the products by N','किसी एक का N बढ़ाओ','एकाचा आकडा N ने वाढवा','kisi ek ka N badhao','ekacha count N vadhva']}
ALT={
 'plus':['I want N extra X','X के N और चाहिए','X आणखी N हवेत','X N aur chahiye','X aanakhi N pahije'],
 'minus':['cut X by N units','X की गिनती N घटा दो','X ची संख्या N ने घटवा','X se N ghata dena','X madhun N vaja kara'],
 'set':['bring X to N units','X के बस N चाहिए','X आता फक्त N हवे','X sirf N karna','X fakt N pahije'],
 'match':['copy the count of Y over to X','Y की संख्या X पर लगाओ','Y इतके X सुद्धा घ्या','Y jitna hi X chahiye','Y itkech X dya'],
 'keep':['no change to X','X जैसा है वैसा रहे','X जसे आहे तसेच असू द्या','X jaisa hai waisa rahe','X ahe tasach rahu dya'],
 'undo':['revert my previous edit','अभी जो बदला उसे पलटो','आत्ताचा बदल मागे घ्या','pichla edit wapas lo','magcha edit radd kara'],
 'clear':['cancel every item','सारा सामान हटा देना','सर्व वस्तू काढून टाका','saari cheeze hatao','saglya vastu kadha'],
 'drop':['discard X entirely','X बिल्कुल नहीं चाहिए','X पूर्ण काढून टाका','X bilkul nahi chahiye','X purna kadhun taka'],
 'ask':['add N to one of those','उनमें से एक में N जोड़ो','त्यातल्या एकात N घाला','inme se ek mein N daalo','tyatla ek N ne vadhva']}
def build():
    rng=random.Random(173)
    for test in [False,True]:
        base=[json.loads(x) for x in (ROOT/'train.jsonl').read_text().splitlines()] if not test else []
        seen={r['prompt'] for r in base}
        items=ITEMS[2 if test else 0].split()
        total=150 if test else 1200
        for i in range(total):
            while True:
                li=i%5
                labels=[w.split('/')[li] for w in rng.sample(items,3)]
                if i%2: labels=[w.split('/')[0] for w in rng.sample(items,3)]
                cart=dict(zip('ABC',rng.sample(range(5,16),3)))
                a,b,c=rng.sample('ABC',3)
                n,m=rng.sample(range(1,5),2)
                def turn(k,x,y,num,l):
                    msg=(ALT if test else TURNS)[k][l].replace('X',labels[ord(x)-65]).replace('Y',labels[ord(y)-65]).replace('N',str(num))
                    edit={'plus':['add',x,num],'minus':['add',x,-num],'set':['set',x,num],'drop':['set',x,0],'match':['copy',x,y]}.get(k,[k])
                    return msg,[edit]
                first=rng.choice(['plus','plus','minus','minus','set','match','drop'])
                lead=[turn(first,a,b,n,li)]
                if i%3==0:lead.append(turn(rng.choice(['plus','minus','match','set']),c,b,m,(li+2)%5))
                end=rng.choice([('undo','clear'),('keep','drop'),('plus','set'),('minus','set'),('match','keep'),('ask','plus'),('undo','keep')])
                lang=(li+1)%5 if i%2 else li
                examples=[]
                for k in end:
                    turns=lead+[turn(k,b,a,m,lang)]
                    msg=' / '.join(t[0] for t in turns)
                    program=[t[1] for t in turns]
                    status,final,_=replay(cart,program)
                    assert (status=='ask')==(k=='ask')
                    prompt=RULE+'\nCart: '+', '.join(f'{key}={label} ({cart[key]})' for key,label in zip(cart,labels))+'\nCustomer: '+msg
                    examples.append(dict(prompt=prompt,completion=json.dumps(program,separators=(',',':')),lang=LANG[li] if not i%2 and len(turns)==2 else 'mixed-turn',pair=f'chain-{test}-{i}',kind='chain'+str(len(turns)),cart=cart,status=status,final=final))
                if len({(x['status'],tuple(x['final'].values())) for x in examples})==2 and not any(x['prompt'] in seen for x in examples):break
            seen.update(x['prompt'] for x in examples)
            base.extend(examples)
        rng.shuffle(base)
        file=ROOT/('challenge.jsonl' if test else 'curriculum.jsonl')
        file.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in base))
        print(file.name,len(base),hashlib.sha256(file.read_bytes()).hexdigest())
        print(Counter((len(p),p[0][0][0]) for p in map(lambda x:json.loads(x['completion']),base)))
        if not test:
            with open(ROOT/'CartEditV2.csv','w',newline='') as f:
                w=csv.writer(f);w.writerow(['prompt','completion']);w.writerows((r['prompt'],r['completion']) for r in base)
if __name__=='__main__':build()
