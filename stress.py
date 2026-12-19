"""A separate development stress set. Free phrasing, fixed three IDs, no training use."""
from generate import json,RULE,ROOT,replay
from evaluate import inspect_result
# Counterfactuals intentionally include unseen discourse markers and native digits.
CASES=[
('en','Actually, bump the cocoa up by two please.','+A2','Actually, bring the cocoa down to two please.','=A2'),
('en','Just the lemon goes. I still need the cocoa.','!B','Just the cocoa goes. I still need the lemon.','!A'),
('en','One less soda would be great.','-C1','One soda would be plenty.','=C1'),
('en','Bin the cocoa / Wait, put it back.','!A U','Bin the cocoa / Wait, scrap the entire order.','!A X'),
('en','Take one off, please.','?','Take one off the lemon, please.','-B1'),
('hi','भैया, नींबू दो और डाल देना।','+B2','भैया, नींबू दो ही भेजना।','=B2'),
('hi','कोको हटा देना, सोडा नहीं।','!A','सोडा हटा देना, कोको नहीं।','!C'),
('hi','नींबू में से २ निकालिए।','-B2','नींबू बस २ रखिए।','=B2'),
('hi','सोडा चार चाहिए / नींबू भी उतने ही भेजना।','=C4 B<C','सोडा चार चाहिए / नींबू जितने थे उतने ही भेजना।','=C4 K'),
('hi','तीन और भेज देंगे?','?','तीन सोडा और भेज देंगे?','+C3'),
('mr','लिंबू दोन जास्त द्या बरं.','+B2','लिंबू दोनच द्या बरं.','=B2'),
('mr','सोडा नको, कोको चालेल.','!C','कोको नको, सोडा चालेल.','!A'),
('mr','लिंबू २ ने कमी करा.','-B2','लिंबू २ वर आणा.','=B2'),
('mr','कोको काढून टाका / थांबा, परत ठेवा.','!A U','कोको काढून टाका / थांबा, अख्खी ऑर्डर रद्द करा.','!A X'),
('mr','आणखी एक हवे आहे.','?','आणखी एक लिंबू हवे आहे.','+B1'),
('mix','Soda do aur pls','+C2','Soda do hi pls','=C2'),
('mix','Nimbu तीन करा / cocoa pan titkach.','=B3 A<B','Nimbu तीन करा / cocoa asach theva.','=B3 K'),
('mix','cocoa hata dena yaar, soda rehne de','!A','soda hata dena yaar, cocoa rehne de','!C'),
('mix','Soda madhun 2 kami, please','-C2','Soda fakt 2, please','=C2'),
('mix','Ek extra add kar na','?','Ek extra cocoa add kar na','+A1')]
def decode(x):
    if x in ['U','X','K','?']:return [{'U':'undo','X':'clear','K':'keep','?':'ask'}[x]]
    if x.startswith('!'):return ['set',x[1],0]
    if '<' in x:return ['copy',x[0],x[2]]
    return ['set' if x[0]=='=' else 'add',x[1],int(x[2:])*(-1 if x[0]=='-' else 1)]
def write():
    rows=[]
    for i,(lang,l,lc,r,rc) in enumerate(CASES):
        names={'en':['cocoa','lemon','soda'],'hi':['कोको','नींबू','सोडा'],'mr':['कोको','लिंबू','सोडा'],'mix':['cocoa','Nimbu','Soda']}[lang]
        cart={'A':5,'B':7,'C':6}
        for m,cmd in [(l,lc),(r,rc)]:
            p=[[decode(x)] for x in cmd.split()]
            status,final,_=replay(cart,p)
            prompt=RULE+'\nCart: '+', '.join(f'{k}={v} ({cart[k]})' for k,v in zip(cart,names))+'\nCustomer: '+m
            row=dict(prompt=prompt,completion=json.dumps(p,separators=(',',':')),lang=lang,pair='stress-'+str(i),kind='free',cart=cart,status=status,final=final)
            assert inspect_result(row,row['completion'])['state']
            rows.append(row)
        assert (rows[-1]['status'],rows[-1]['final'])!=(rows[-2]['status'],rows[-2]['final'])
    (ROOT/'stress.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
if __name__=='__main__':write()
