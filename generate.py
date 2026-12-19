"""CartEdit. Build contrast pairs from executable operations. Python 3.10+."""
import csv, json, random, hashlib
from pathlib import Path
from replay import replay
ROOT=Path(__file__).parent/'data'
LANG=['en','hi','mr','hi-Latn','mr-Latn']
ITEMS=[
'tea/चाय/चहा/chai/chaha coffee/कॉफी/कॉफी/coffee/coffee rice/चावल/तांदूळ/chawal/tandul milk/दूध/दूध/doodh/dudh soap/साबुन/साबण/sabun/saban sugar/चीनी/साखर/cheeni/sakhar bread/ब्रेड/ब्रेड/bread/bread salt/नमक/मीठ/namak/meeth oil/तेल/तेल/tel/tel flour/आटा/पीठ/atta/peeth',
'corn/मक्का/मका/makka/maka butter/मक्खन/लोणी/makkhan/loni mango/आम/आंबा/aam/amba pasta/पास्ता/पास्ता/pasta/pasta',
'curd/दही/दही/dahi/dahi honey/शहद/मध/shahad/madh biscuits/बिस्कुट/बिस्किट/biscuit/biscuit juice/जूस/रस/juice/ras pepper/कालीमिर्च/मिरी/kali-mirch/miri cheese/चीज़/चीज/cheese/cheese oats/ओट्स/ओट्स/oats/oats']
# Each line is a minimal semantic contrast. The final two variants are reserved.
PAIRS=[
('more-total','add','set',[
'add n more x|make it n x total;increase x by n|set x to n;x plus n|x only n;put another n units of x in|bring x to n units;I need n extra x|I need exactly n x altogether',
'x में n और जोड़ो|x कुल n रखो;x n और डालो|x n ही डालो;x की मात्रा n बढ़ाओ|x की मात्रा n करो;x के n और पैकेट रखो|x के सिर्फ n पैकेट रखो;x अभी जितना है उससे n ज्यादा|x मिलाकर बस n',
'x आणखी n घ्या|x एकूण n ठेवा;x मध्ये n वाढवा|x n करा;x अजून n टाका|x फक्त n टाका;x चे n जादा पॅक हवेत|x चे n च पॅक हवेत;x सध्यापेक्षा n जास्त हवे|x सगळे मिळून n हवे',
'x n aur daalo|x total n rakho;x mein n add karo|x n hi karo;x n extra|x bas n;x ke n aur pack chahiye|x ke sirf n pack chahiye;abhi se n zyada x|sab mila ke n x',
'x ajun n taka|x ekun n theva;x n vadhva|x n kara;x n extra|x fakt n;x che aanakhi n pack dya|x che n ch pack dya;x ahe tyapeksha n jast|x sagle milun n']),
('less-total','sub','set',[
'reduce x by n|reduce x to n;take n off x|keep n x;x minus n|x exactly n;n fewer x|only n x left please;cut the quantity of x by n|cut the quantity of x down to n',
'x में से n घटाओ|x घटाकर n रखो;x n कम करो|x n ही रखो;x से n निकालो|x के n रखो;x के n पैकेट कम|x के n पैकेट बस;x पहले से n कम चाहिए|x अब सिर्फ n चाहिए',
'x मधून n काढा|x फक्त n ठेवा;x n कमी करा|x n च ठेवा;x n घटवा|x एकूण n करा;x चे n पॅक कमी|x चे फक्त n पॅक;x आधीपेक्षा n कमी हवे|x आता केवळ n हवे',
'x n kam karo|x n hi rakho;x se n hatao|x bas n rakho;x minus n|x total n;x ke n packet kam|x ke sirf n packet;pehle se n kam x|ab keval n x',
'x n kami kara|x n ch theva;x madhun n kadha|x fakt n theva;x minus n|x total n;x che n pack kami|x che n ch pack;adhi peksha n kami x|ata kevhal n x']),
('scope','drop','swap',[
'remove x keep y|keep x remove y;no x keep y|no y keep x;drop x not y|drop y not x;take out x leave y alone|take out y leave x alone;keep y and get rid of x|keep x and get rid of y',
'x हटाओ y रखो|x रखो y हटाओ;x नहीं चाहिए y रखो|y नहीं चाहिए x रखो;x निकालो y नहीं|y निकालो x नहीं;x हटा दो y रहने दो|y हटा दो x रहने दो;y रहने देना और x निकाल देना|x रहने देना और y निकाल देना',
'x नको y ठेवा|x ठेवा y नको;x काढा y ठेवा|y काढा x ठेवा;x रद्द करा y नाही|y रद्द करा x नाही;x नको पण y राहू द्या|y नको पण x राहू द्या;y असू द्या आणि x काढून टाका|x असू द्या आणि y काढून टाका',
'x hatao y rakho|x rakho y hatao;x nahi chahiye y rakho|y nahi chahiye x rakho;x nikalo y nahi|y nikalo x nahi;x hata do y rehne do|y hata do x rehne do;y rakhna aur x nikaal dena|x rakhna aur y nikaal dena',
'x nako y theva|x theva y nako;x kadha y theva|y kadha x theva;x cancel kara y nahi|y cancel kara x nahi;x nako pan y rahu dya|y nako pan x rahu dya;y asu dya ani x kadhun taka|x asu dya ani y kadhun taka']),
('reference','copy','hold',[
'set x to n / match y to x|set x to n / leave y alone;x total n / y the same as x|x total n / y as before;x n please / y just as many|x n please / y unchanged;x should be n / copy that quantity to y|x should be n / keep the old y count;make x n / give me that many y too|make x n / leave y at its original amount',
'x n करो / y भी उतना|x n करो / y पहले जितना;x कुल n / y भी बराबर|x कुल n / y वही पुराना;x n रखो / y भी x जितना|x n रखो / y मत बदलो;x सिर्फ n / y भी इतने ही|x सिर्फ n / y वैसे ही रहने दो;x अब n चाहिए / y की गिनती भी x जितनी|x अब n चाहिए / y की गिनती पुरानी रखो',
'x n करा / y पण तेवढेच|x n करा / y तसंच ठेवा;x एकूण n / y सुद्धा तेवढे|x एकूण n / y आधीइतके;x n ठेवा / y पण x इतके|x n ठेवा / y बदलू नका;x फक्त n / y देखील तितकेच|x फक्त n / y तसेच राहू द्या;x आता n हवे / y ची संख्या x एवढी करा|x आता n हवे / y ची जुनी संख्या ठेवा',
'x n karo / y bhi utna|x n karo / y pehle jitna;x total n / y bhi barabar|x total n / y same as before;x n rakho / y bhi x jitna|x n rakho / y mat badlo;x sirf n / y bhi itne hi|x sirf n / y waise hi rehne do;x ab n chahiye / y ka count x ke barabar|x ab n chahiye / y ka purana count rakho',
'x n kara / y pan tevdhech|x n kara / y tasach theva;x ekun n / y suddha tevde|x ekun n / y adhiitke;x n theva / y pan x itke|x n theva / y badlu naka;x fakt n / y dekhil titkech|x fakt n / y tasech rahu dya;x ata n have / y chi sankhya x evdhi kara|x ata n have / y chi juni sankhya theva']),
('undo','undo','clear',[
'remove x / undo that|remove x / cancel everything;drop x / reverse last change|drop x / clear cart;no x / undo|no x / cancel order;delete x / put that back|delete x / empty my basket;take x out / restore the previous basket|take x out / cancel the entire order',
'x हटाओ / पिछला बदलाव वापस लो|x हटाओ / पूरा ऑर्डर रद्द करो;x निकालो / वापस डालो|x निकालो / सब निकालो;x नहीं / अनडू करो|x नहीं / ऑर्डर कैंसल करो;x हटा दो / फिर से पहले जैसा करो|x हटा दो / कार्ट खाली करो;x निकाल देना / आखिरी बदलाव पलट दो|x निकाल देना / पूरी खरीद रद्द कर दो',
'x काढा / शेवटचा बदल रद्द करा|x काढा / पूर्ण ऑर्डर रद्द करा;x नको / परत ठेवा|x नको / सगळे काढा;x काढा / अनडू करा|x काढा / ऑर्डर कॅन्सल करा;x काढून टाका / पूर्वीसारखे करा|x काढून टाका / कार्ट रिकामी करा;x नकोय / मागचा बदल मागे घ्या|x नकोय / संपूर्ण खरेदी रद्द करा',
'x hatao / last change undo|x hatao / sab cancel;x nikalo / wapas daalo|x nikalo / sab nikalo;x nahi / undo karo|x nahi / order cancel karo;x hata do / pehle jaisa kar do|x hata do / cart khali karo;x nikaal dena / aakhri change palat do|x nikaal dena / pura order radd karo',
'x kadha / last change undo|x kadha / sagla cancel;x nako / parat theva|x nako / sagle kadha;x kadha / undo kara|x kadha / order cancel kara;x kadhun taka / purvisarkhe kara|x kadhun taka / cart rikami kara;x nakoy / magcha badal mage ghya|x nakoy / sampurna kharedi radd kara']),
('missing','ask','add',[
'add n more|add n more x;n extra please|n extra x please;increase by n|increase x by n;another n units|another n units of x;could you include n more|could you include n more x',
'n और डालो|x n और डालो;n ज्यादा चाहिए|x n ज्यादा चाहिए;n बढ़ाओ|x n बढ़ाओ;n पैकेट और|x के n पैकेट और;n और जोड़ देना|x में n और जोड़ देना',
'अजून n टाका|x अजून n टाका;n जादा हवे|x n जादा हवे;n वाढवा|x n वाढवा;आणखी n पॅक|x चे आणखी n पॅक;n जास्त घालाल का|x मध्ये n जास्त घालाल का',
'n aur daalo|x n aur daalo;n extra chahiye|x n extra chahiye;n badhao|x n badhao;n packet aur|x ke n packet aur;n aur jod dena|x mein n aur jod dena',
'ajun n taka|x ajun n taka;n jada have|x n jada have;n vadhva|x n vadhva;aanakhi n pack|x che aanakhi n pack;n jast ghalal ka|x madhye n jast ghalal ka'])]
RULE='Return only JSON, one list of edits per turn separated in the input by /. Use item IDs. Examples of single edits: ["set","A",2], ["add","B",-1], ["copy","A","B"] (A takes B count), ["keep"], ["undo"], ["clear"], ["ask"]. Remove via set 0. Missing item means ask. Ignore unchanged items unless the whole turn is keep. Wrap edits by turn, e.g. [[["set","A",2]],[["undo"]]].'
def make():
    rng=random.Random(9871)
    ROOT.mkdir(exist_ok=True)
    seen=set()
    for split,(name,size) in enumerate([('train',40),('dev',5),('test',10)]):
        rows=[]
        for li,lang in enumerate(LANG):
            items=[row.split('/')[li] for row in ITEMS[split].split()]
            for kind,k1,k2,templates in PAIRS:
                for i in range(size):
                    while True:
                        names=rng.sample(items,3)
                        a,b=rng.sample('ABC',2)
                        n=rng.randint(1,5)
                        cart={k:rng.randint(1,12) for k in 'ABC'}
                        if kind=='less-total' and (cart[a]<=n or cart[a]==2*n):continue
                        if kind=='reference' and cart[b]==n:continue
                        t=rng.randrange(3) if split==0 else split+2
                        subs={'x':names[ord(a)-65],'y':names[ord(b)-65],'n':str(n)}
                        msgs=[' '.join(subs.get(w,w) for w in m.split()) for m in templates[li].split(';')[t].split('|')]
                        start=RULE+'\nCart: '+', '.join(f'{k}={label} ({cart[k]})' for k,label in zip(cart,names))+'\nCustomer: '
                        if not any(start+msg in seen for msg in msgs):break
                    op={'set':[['set',a,n]],'add':[['add',a,n]],'sub':[['add',a,-n]],'drop':[['set',a,0]],'swap':[['set',b,0]],'ask':[['ask']]}
                    prog={k:[v] for k,v in op.items()}
                    for k,v in [('copy',['copy',b,a]),('hold',['keep']),('undo',['undo']),('clear',['clear'])]:
                        prog[k]=[op['set' if k in ('copy','hold') else 'drop'],[v]]
                    outcomes=[]
                    for msg,k in zip(msgs,[k1,k2]):
                        prompt=start+msg
                        assert prompt not in seen
                        seen.add(prompt)
                        status,final,_=replay(cart,prog[k])
                        assert (status=='ask')==(k=='ask')
                        outcomes.append((status,final))
                        rows.append(dict(prompt=prompt,completion=json.dumps(prog[k],separators=(',',':')),lang=lang,pair=f'{name}-{lang}-{kind}-{i}',kind=kind,cart=cart,status=status,final=final))
                    assert outcomes[0]!=outcomes[1]
        rng.shuffle(rows)
        path=ROOT/(name+'.jsonl')
        path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
        print(name,len(rows),hashlib.sha256(path.read_bytes()).hexdigest())
        if split==0:
            with open(ROOT/'CartEdit.csv','w',newline='') as f:
                writer=csv.writer(f)
                writer.writerow(['prompt','completion'])
                writer.writerows((r['prompt'],r['completion']) for r in rows)
if __name__=='__main__':make()
