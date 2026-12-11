import yaml

from ..paths import resolve_path
from .loader import plain


def snapshot(config):
    path = resolve_path(config.logging.output)
    path.mkdir(parents=True, exist_ok=True)
    (path / 'config.yaml').write_text(yaml.safe_dump(plain(config), sort_keys=False))
    return path
