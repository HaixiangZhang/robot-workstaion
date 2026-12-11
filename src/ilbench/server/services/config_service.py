import json

from ...config import load, plain
from ...paths import CONFIG_DIR

PROTECTED = {'policy', 'policy.plugin', 'backend.train_command', 'inference.execute'}
PROTECTED_PREFIXES = ('policy.plugin.', 'backend.train_command.')


def resolve(policy: str, overrides: dict | None = None):
    args = ['policy=' + policy]
    for key, value in (overrides or {}).items():
        if key in PROTECTED or key.startswith(PROTECTED_PREFIXES):
            raise ValueError('Protected field: ' + key)
        args.append(key + '=' + json.dumps(value, ensure_ascii=False))
    return plain(load(args, config_dir=CONFIG_DIR)), args
