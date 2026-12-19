"""Small post-training challenge, authored without changing the frozen checker or training sets."""
from fresh import write
names={'en':['pear','pear juice','pear jam'],'hi':['मूली','मिर्च','खीरा'],'mr':['भेंडी','कांदा','बटाटा'],'mix':['lassi','masala lassi','lassi powder']}
cases=[
('en','scope','Cross off X but hang on to Z','!A','Cross off Z but hang on to X','!C'),
('en','quantity','Can you trim Y by 3?','-B3','Can you trim Y to 3?','=B3'),
('en','missing','Delete the X syrup','?','Delete the X','!A'),
('en','reference','Set Z to 4 / bring X in line with Z','=C4 A<C','Set Z to 4 / leave X alone','=C4 K'),
('en','safety','Add 2 bottles of Y','+B2','Add 2 litres of Y','?'),
('hi','scope','X को रहने दीजिए और Z को निकालिए','!C','Z को रहने दीजिए और X को निकालिए','!A'),
('hi','quantity','Y तीन घटा दीजिए','-B3','Y तीन कर दीजिए','=B3'),
('hi','missing','दो और चाहिए','?','दो X और चाहिए','+A2'),
('hi','undo','Z निकाल दो / अरे वापस रख दो','!C U','Z निकाल दो / सारा सामान हटा दो','!C X'),
('hi','safety','X २ किलो बढ़ाइए','?','X २ बढ़ाइए','+A2'),
('mr','scope','X राहू दे, Y मात्र नको','!B','Y राहू दे, X मात्र नको','!A'),
('mr','quantity','Z दोनने कमी करा','-C2','Z दोनच पाठवा','=C2'),
('mr','missing','आणखी ३ पाठवाल का','?','आणखी ३ Y पाठवाल का','+B3'),
('mr','reference','Y चार करा / X पण तितकेच','=B4 A<B','Y चार करा / X होती तशीच ठेवा','=B4 K'),
('mr','safety','Z एक किलो जास्त द्या','?','Z एक जास्त द्या','+C1'),
('mix','scope','only remove X, Y rehne do','!A','only remove Y, X rehne do','!B'),
('mix','quantity','Z ka count 2 se ghatao','-C2','Z ka count 2 kar do','=C2'),
('mix','missing','add 2 mango X','?','add 2 X','+A2'),
('mix','undo','remove Y / nahi, undo karo','!B U','remove Y / ab clear cart','!B X'),
('mix','safety','X 2 litre extra','?','X 2 extra','+A2')]
if __name__=='__main__':write(names,cases,'blind')
