"""Apply the public CartEdit AutoScientist adapter to the pinned multimodal base."""
from pathlib import Path
import argparse,shutil,hashlib
from peft import PeftModel
from transformers import AutoModelForImageTextToText
from safetensors.torch import load_file
import torch
ap=argparse.ArgumentParser()
for arg in ('base','adapter','destination'):ap.add_argument(arg,type=Path)
a=ap.parse_args()
with (a.base/'model.safetensors-00001-of-00001.safetensors').open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='aa33250c4fc64891ddfaba3a314fd9542ea371843c387178b425fbcc5ed680b1'
base=AutoModelForImageTextToText.from_pretrained(a.base,dtype='auto')
model=PeftModel.from_pretrained(base,a.adapter).eval()
state=load_file(a.adapter/'adapter_model.safetensors')
matched=0
for name,weight in model.named_parameters():
    if '.lora_' in name:
        assert torch.equal(weight.detach().float(),state[name.replace('.default.','.')].float())
        matched+=1
assert matched==len(state)==192,matched
print(matched,'adapter tensors matched',flush=True)
merged=model.merge_and_unload(safe_merge=True)
a.destination.mkdir(parents=True,exist_ok=False)
merged.save_pretrained(a.destination,safe_serialization=True,max_shard_size='5GB')
for f in ['chat_template.jinja','tokenizer.json','tokenizer_config.json','preprocessor_config.json','video_preprocessor_config.json','LICENSE']:
    shutil.copyfile(a.base/f,a.destination/f)
