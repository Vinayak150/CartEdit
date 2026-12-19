"""Record real local model outputs for the fixed prompts embedded in the demo."""
from pathlib import Path
import ast,json,sys
from mlx_lm import load, generate
import serve
from replay import replay

html=Path('index.html').read_text()
examples=ast.literal_eval(html.split(' demos=',1)[1].split('let ready=',1)[0].strip())
serve.generate=generate
serve.model,serve.tok=load(sys.argv[1])
records=[]
for title,message,expected in examples:
    values=[2,5,3]
    answer=serve.predict(dict(names=['Tea','Coffee','Sugar'],values=values,message=message))
    status,cart,_=replay(dict(zip('ABC',values)),expected)
    answer.update(message=message,expected=list(cart.values()),expected_status=status)
    print(title,answer['raw'],answer['status'],answer['final'],answer['expected'],flush=True)
    records.append(answer)
Path('results/demo4.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
