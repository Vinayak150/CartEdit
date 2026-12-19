import itertools
import json
import unittest
from serve import preview
from grounded import grounded

class TestGrounded(unittest.TestCase):
    def result(self,msg,raw="null"):
        return preview(['Tea','Coffee','Sugar'],[2,5,3],msg,raw)
    def test_grounding(self):
        wrong='[[["set","A",0]]]'
        r=self.result("Retain Tea, drop Coffee",wrong)
        self.assertEqual(r['raw'],wrong)
        self.assertEqual(r['final'],[2,0,3])
        self.assertEqual(r['program'],[[['set','B',0]]])
    def test_product_roles(self):
        for labels in itertools.permutations(['Tea','Coffee','Sugar']):
            for request in ['Tea ठेवा Coffee नको','Coffee हटाओ Tea रखो','keep Tea and remove Coffee']:
                p,_=grounded(labels,[1,2,3],request,'invalid')
                self.assertEqual(p,[[['set','ABC'[labels.index('Coffee')],0]]])
    def test_numbers(self):
        for msg,expected in [('Coffee do kam karo',3),('Coffee do hi rakho',2),('Coffee दो कम करो',3),('Coffee दोनच द्या',2),('Coffee २ कमी करा',3),('Coffee हटा दो',0)]:
            self.assertEqual(self.result(msg)['final'][1],expected,msg)
    def test_ambiguity(self):
        for msg in ['remove Coffee or Tea','add 4 more','do not remove Sugar','Tea 2 kg extra','remove Vanilla','add -3 Tea','add 1.2 Tea','Tea 1000 please','remove Tea and missing','clear all except Tea','undo','take 9 off Coffee','clear cart / undo / undo']:
            r=self.result(msg,'[[["clear"]]]')
            self.assertEqual(r['status'],'ask',msg)
            self.assertEqual(r['final'],[2,5,3],msg)
    def test_no_partial_preview(self):
        r=self.result('add three more / remove Tea')
        self.assertEqual((r['status'],r['final']),('invalid',[2,5,3]))
    def test_longest_name(self):
        r=preview(['milk','oat milk','soap'],[1,2,3],'remove oat milk','')
        self.assertEqual(r['final'],[1,0,3])
    def test_untrusted_model(self):
        for raw in ['[[["clear"]]]','[[["add","A",99]]]','[[["set","B",true]]]','[{}]','null','{}','[]','malformed']:
            self.assertEqual(self.result('Coffee 2 more',raw)['final'],[2,7,3])
    def test_ambiguous_units_and_modifiers(self):
        for msg in ["remove organic Tea", "add two liters Coffee", "remove decaf Coffee", "Tea 2 ml extra", "remove green Tea", "Sugar मत हटाओ"]:
            self.assertEqual(self.result(msg)['status'],'ask',msg)
    def test_relative(self):
        self.assertEqual(self.result("Bring Coffee down by one.")['final'][1],4)
        self.assertEqual(self.result("Bring Coffee down to one.")['final'][1],1)
    def test_product_fragments(self):
        for text in ["Delete the Tea syrup", "add 2 caramel Coffee", "please remove Coffee concentrate", "add 3 instant Coffee"]:
            r=self.result(text,'[[["set","B",0]]]')
            self.assertEqual((r["status"],r["final"]),("ask",[2,5,3]),text)
        exact=preview(["Coffee","caramel Coffee","Tea"],[2,5,3],"add 2 more caramel Coffee","")
        self.assertEqual(exact["final"],[2,7,3])
        self.assertEqual(self.result("remove Tea / remove Coffee syrup")["final"],[0,5,3])
        self.assertEqual(self.result("remove Tea syrup / remove Coffee")["final"],[2,5,3])
    def test_canonical(self):
        from numerals import canonical
        names=["Three Roses","Coffee","Tea"]
        for text,expected in [("Three Roses do kam karo","Three Roses 2 kam karo"),("Coffee हटा दो","Coffee हटा दो"),("Tea दो ही रखो","Tea 2 ही रखो"),("Coffee २ extra","Coffee 2 extra"),("do not remove Tea","do not remove Tea")]:
            self.assertEqual(canonical(names,text),expected)
    def test_hindi_restore_after_removal(self):
        self.assertEqual(self.result("Tea निकाल दो / अरे वापस रख दो")["program"],[[["set","A",0]],[["undo"]]])
        self.assertEqual(self.result("वापस रख दो")["status"],"ask")
        self.assertEqual(self.result("Coffee 3 करो / वापस रख दो")["status"],"ask")
    def test_reversal(self):
        r=self.result('Tea total 4 / match Coffee to Tea / undo')
        self.assertEqual(r['final'],[4,5,3])
        self.assertEqual(r['steps'][1]['counts'],[4,4,3])
if __name__=='__main__':unittest.main()
