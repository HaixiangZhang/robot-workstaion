import pytest
from types import SimpleNamespace as S
from ilbench.runtime.safety import Safety
from ilbench.evaluate import summarize
from ilbench.config import load
from ilbench.policies.registry import load_plugin
@pytest.mark.parametrize('name',['bc','act','smolvla','pi05','groot_n15'])
def test_plugin(name):
    c=load(['policy='+name]); assert c.policy.name==name; assert load_plugin(c)
def test_safety():
    s=Safety(S(lower=[-1],upper=[1],max_delta=[.2])); s.check([.1],[0])
    with pytest.raises(ValueError): s.check([.5],[0])
def test_metrics(): assert summarize([{'success':True},{'success':False}])['success_rate']==.5
