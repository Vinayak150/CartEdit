"""Merge a CartEdit MLX adapter into the pinned original HF Qwen3.5-0.8B tensors."""
import argparse,json,hashlib,shutil
from pathlib import Path
import torch
from safetensors.torch import load_file,save_file

def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def merge(src,adapter,dest):
    weight=src/'model.safetensors-00001-of-00001.safetensors'
    if sha(weight)!='04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696':
        raise ValueError('Expected the original Qwen/Qwen3.5-0.8B at revision 2fc06364715b967f1860aea9cf38778875588b17')
    cfg=json.loads((adapter/'adapter_config.json').read_text())
    scale=cfg['lora_parameters']['scale']
    lora=load_file(adapter/'adapters.safetensors')
    layers=load_file(weight)
    changed=set()
    for k in sorted(lora):
        if not k.endswith('.lora_a'):continue
        name=k.removesuffix('.lora_a')
        assert name.startswith('language_model.model.layers.')
        target=name.replace('language_model.model.','model.language_model.',1)+'.weight'
        delta=(scale*lora[name+'.lora_b'].T.float())@lora[k].T.float()
        assert delta.shape==layers[target].shape and torch.isfinite(delta).all()
        layers[target]=layers[target]+delta.to(layers[target].dtype)
        changed.add(target)
    assert len(changed)>0 and len(changed)*2==len(lora)
    dest.mkdir(exist_ok=False,parents=True)
    for name in ['config.json','chat_template.jinja','tokenizer.json','tokenizer_config.json','LICENSE','preprocessor_config.json','video_preprocessor_config.json']:
        if (src/name).is_file():shutil.copyfile(src/name,dest/name)
    save_file(layers,dest/'model.safetensors',metadata={'format':'pt'})
    (dest/'NOTICE').write_text('CartEdit modifies Qwen/Qwen3.5-0.8B by merging learned LoRA updates into the text model. Original model by the Qwen team. Text tasks only.\n')
    print(len(changed),'updated tensors',sha(dest/'model.safetensors'))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ['base','adapter','destination']:ap.add_argument(name,type=Path)
    a=ap.parse_args()
    merge(a.base,a.adapter,a.destination)
