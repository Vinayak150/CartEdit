import unittest, json
from audit import audit
from evaluate import inspect_result,load_rows
from replay import replay
class TestCart(unittest.TestCase):
    def test_partitions(self):
        sets={s:audit(s)[0] for s in ('curriculum','test','dev','challenge')}
        self.assertEqual(len(set.union(*sets.values())),6000)
        self.assertTrue(audit('train')[0]<sets['curriculum'])
    def test_invalid(self):
        row=next(x for x in load_rows('data/test.jsonl') if x['status']=='ask')
        for raw in ['','[]','[[]]','[[["set","A",true]]]','[[["add","B",1.5]]]','[[["add","C",-9999]]]','[[["set","D",0]]]','[[["copy","B","X"]]]','[[["buy","B",3]]]','[[["set","A",3],["undo"]]]','[[["ask"]],[["ask"]]]','NaN']:
            self.assertFalse(inspect_result(row,raw)['state'],raw)
    def test_premature_stop(self):
        row=dict(cart={'A':2},completion='[[],[]]',status='ask',final={'A':2})
        for first in [['undo'],['ask'],['add','A',-3]]:
            self.assertFalse(inspect_result(row,json.dumps([[first],[['ask']]]))['valid'])
    def test_unknown_rollback(self):
        cart={'A':3,'B':6}
        for op in [['set','D',3],['add','A',-99],['copy','A','?'],['set','B',True],['apply']]:
            self.assertEqual(replay(cart,[[['set','A',2]],[['set','B',4],op]]),('ask',{'A':2,'B':6},2))
            self.assertEqual(cart,{'A':3,'B':6})
    def test_order(self):
        self.assertEqual(replay({'A':2,'B':3},[[['set','A',4]],[['copy','B','A']],[['undo']]])[1],{'A':4,'B':3})
    def test_metamorphic(self):
        for r in load_rows('data/test.jsonl'):
            trans={'A':'B','B':'C','C':'A'}
            rename=lambda d:{trans[k]:v for k,v in d.items()}
            p=json.loads(r['completion'])
            rev=[[[trans.get(w,w) for w in step] for step in turn] for turn in p]
            self.assertEqual(replay(rename(r['cart']),rev)[:2],(r['status'],rename(r['final'])))
if __name__=='__main__':unittest.main()
