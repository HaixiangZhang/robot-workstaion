import json,time
import numpy as np
from .config import load,snapshot
from .hub import disable
from .models import require
from .policies.registry import load_plugin
from .data.dataset import dataset,split

def run(c):
    disable(c); require(c,'infer')
    if c.inference.execute: raise ValueError('hardware execution is outside this hardware-independent release')
    ds=dataset(c); ids=set(split(ds,c)[c.inference.split]); predict=load_plugin(c).runtime(c)
    rows=[]; previous=None
    for i,e in enumerate(ds.hf_dataset['episode_index']):
        e=int(e)
        if e not in ids: continue
        if e!=previous and hasattr(predict,'reset'): predict.reset()
        previous=e; obs=ds[i]; t=time.perf_counter(); a=np.asarray(predict(obs)); elapsed=time.perf_counter()-t
        target=np.asarray(obs['action']);
        if a.shape!=target.shape or not np.isfinite(a).all(): raise ValueError('invalid prediction')
        rows.append({'episode':e,'index':i,'action':a.tolist(),'target':target.tolist(),'mse':float(np.mean((a-target)**2)),'latency_ms':elapsed*1000})
        if len(rows)>=c.inference.max_steps: break
    if not rows: raise ValueError('no evaluation frames')
    p=snapshot(c); (p/'predictions.json').write_text(json.dumps(rows,indent=2)); print(json.dumps({'frames':len(rows),'mse':float(np.mean([r['mse'] for r in rows])),'latency_ms':float(np.mean([r['latency_ms'] for r in rows]))}))

def main(argv=None):
    run(load(argv))
    return 0

if __name__=='__main__': raise SystemExit(main())
