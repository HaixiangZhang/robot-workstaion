import os

from .paths import PROJECT_ROOT, resolve_path

ROOT = PROJECT_ROOT
OFFLINE_VARS = {
    'HF_HUB_OFFLINE': '1',
    'HF_DATASETS_OFFLINE': '1',
    'TRANSFORMERS_OFFLINE': '1',
    'HF_HUB_DISABLE_TELEMETRY': '1',
    'HF_HUB_DISABLE_IMPLICIT_TOKEN': '1',
}


def local_path(value):
    return resolve_path(value)


def cache_dir(c):
    return local_path(c.hub.cache_dir or 'models')


def env(c=None):
    result = dict(os.environ)
    if c is None or c.hub.get('offline', True):
        result.update(OFFLINE_VARS)
    if c is not None:
        path = cache_dir(c)
        path.mkdir(parents=True, exist_ok=True)
        result.setdefault('HF_HOME', str(path))
    return result


def disable(c=None):
    """把当前进程切到离线模式；须在 import huggingface_hub / lerobot 之前调用。"""
    current = env(c)
    for key in (*OFFLINE_VARS, 'HF_HOME'):
        if key in current:
            os.environ[key] = current[key]
