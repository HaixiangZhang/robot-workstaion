from importlib import import_module
from .base import PolicyPlugin
def load_plugin(c):
    module, name=c.policy.plugin.split(':')
    obj=getattr(import_module(module),name)()
    if not isinstance(obj,PolicyPlugin): raise TypeError('invalid plugin')
    return obj
