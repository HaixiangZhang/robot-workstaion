import subprocess,json
from .base import PolicyPlugin
from ..config import snapshot
from ..data.dataset import dataset,split
from .. import hub
from ..models import require
class Native(PolicyPlugin):
    def train(self,c):
        require(c,'train'); p=snapshot(c); parts=split(dataset(c),c); (p/'split.json').write_text(json.dumps(parts))
        args=[c.backend.train_command,f'--dataset.repo_id={c.dataset.repo_id}',f'--dataset.episodes={json.dumps(parts["train"])}',f'--batch_size={c.train.batch_size}',f'--steps={c.train.steps}',f'--optimizer.lr={c.train.lr}',f'--policy.device={c.train.device}',f'--output_dir={p / "native"}',f'--seed={c.seed}',f'--save_freq={c.train.checkpoint_every}','--policy.push_to_hub=false']
        args.append(f'--policy.path={hub.local_path(c.policy.pretrained)}' if c.policy.pretrained else f'--policy.type={c.policy.native_type}')
        if c.dataset.root: args.append(f'--dataset.root={hub.local_path(c.dataset.root)}')
        if c.train.resume: raise ValueError('native resume requires backend-specific config; use official CLI')
        for k,v in c.train.extra.items():
            if k in {a[2:].split('=')[0] for a in args}: raise ValueError(f'duplicate override {k}')
            args.append(f'--{k}={v}')
        subprocess.run(args,check=True,env=hub.env(c))
    def runtime(self,c):
        require(c,'infer'); hub.disable(c)
        import torch
        from lerobot.configs.policies import PreTrainedConfig
        from lerobot.policies.factory import get_policy_class,make_pre_post_processors
        path=str(hub.local_path(c.inference.checkpoint))
        cfg=PreTrainedConfig.from_pretrained(path); cfg.device=c.inference.device
        model=get_policy_class(cfg.type).from_pretrained(path,config=cfg).to(cfg.device).eval()
        pre,post=make_pre_post_processors(cfg,pretrained_path=path,preprocessor_overrides={'device_processor':{'device':cfg.device}})
        class Runtime:
            def reset(self): model.reset()
            def __call__(self,obs):
                batch={k:v for k,v in obs.items() if k.startswith('observation.') or k=='task'}
                with torch.inference_mode(): return post(model.select_action(pre(batch))).detach().cpu().numpy().reshape(-1)
        return Runtime()
