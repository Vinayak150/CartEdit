"""CPU/CUDA inference with a merged checkpoint. Generation is constrained by the prompt only."""
import argparse,json,torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from generate import RULE
from evaluate import inspect_result
from replay import replay
ap=argparse.ArgumentParser()
ap.add_argument('model')
ap.add_argument('--request',default='Tea 4 karo / Coffee bhi utna / last change undo')
args=ap.parse_args()
tok=AutoTokenizer.from_pretrained(args.model)
model=AutoModelForCausalLM.from_pretrained(args.model,dtype='auto').eval()
if torch.cuda.is_available():model=model.cuda()
else:model=model.float()
prompt=RULE+'\nCart: A=Tea (2), B=Coffee (5), C=Sugar (3)\nCustomer: '+args.request
ids=tok.apply_chat_template([{'role':'user','content':prompt}],enable_thinking=False,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
with torch.inference_mode():
    o=model.generate(**ids,do_sample=False,max_new_tokens=64,eos_token_id=tok.eos_token_id,pad_token_id=tok.pad_token_id)
raw=tok.decode(o[0,ids['input_ids'].shape[1]:],skip_special_tokens=True)
print(raw)
cart={'A':2,'B':5,'C':3}
reference={'cart':cart,'completion':json.dumps([[]]*(1+args.request.count('/'))),'status':'','final':cart}
if inspect_result(reference,raw)['valid']:print(replay(cart,json.loads(raw)))
else:print('Invalid edit request. Original cart retained.')
