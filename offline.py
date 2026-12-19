"""Build the standalone offline 4B preview without modifying the live server."""
import ast,json
from pathlib import Path
from serve import preview
from evaluate import inspect_result
from replay import replay
html=Path('index.html').read_text()
examples=ast.literal_eval(html.split(' demos=',1)[1].split('let ready=',1)[0].strip())
records=json.loads(Path('results/demo4.json').read_text())
for (name,text,expected),record in zip(examples,records,strict=True):
    assert text==record['message']
    status,counts,_=replay(dict(A=2,B=5,C=3),expected)
    assert status==record['expected_status'] and list(counts.values())==record['expected']
    checked=preview(['Tea','Coffee','Sugar'],[2,5,3],text,record['raw'])
    assert all(record[k]==v for k,v in checked.items())
    try:
        if not inspect_result(dict(cart=dict(A=2,B=5,C=3),completion=json.dumps(expected),final=counts,status=status),record['raw'])['valid']:
            raise ValueError("Invalid program")
        state,raw,_=replay(dict(A=2,B=5,C=3),json.loads(record['raw']))
        record['before']=state+' · '+' / '.join(map(str,raw.values()))
    except (ValueError,TypeError):record['before']='Invalid'
html=html.replace('Reference examples','CartEdit 4B · recorded').replace('Use / between turns. Try “by two” and “to two” on the same item.', 'Pick a message above. A slash separates turns. Counts follow Tea / Coffee / Sugar.')
html=html.replace('<div id="steps">','<div id="audit"></div><div id="steps">')
html=html[:html.index('function reference(')]+'''function reference(){
 const r=records[idx]
 display(r)
 const audit=$('audit')
 audit.replaceChildren()
 add(audit,'p','Raw 4B  ·  '+r.before)
 add(audit,'p','Expected  ·  '+r.expected_status+' · '+r.expected.join(' / '))
 const match=r.status===r.expected_status && r.final.join()===r.expected.join()
 $('state').textContent=match?'Preview matches expected state':'Preview error · review required'
 $('proposal').hidden=false
 $('proposal').open=true
 $('code').textContent=JSON.stringify(r.program)
 $('modelout').textContent=r.raw
}
'''+html[html.index('function select(i)'):]
html=html[:html.index("$('run').hidden=true;")]+"""$('run').hidden=true
$('mode').textContent='12 recorded requests · Compare the raw model with the checked preview. No live inference or checkout.'
const records="""+json.dumps(records,ensure_ascii=False).replace('<',r'\u003c')+"""
select(4)
</script></html>
"""
html=html[:html.index('function reset()')]+html[html.index('demos.forEach('):]
html=html.replace('if(ready)run();else reference(demos[i][2])','reference()').replace("$('run').onclick=run","").replace('el.oninput=reset;','')
Path('cartedit-demo.html').write_text(html)
