from .config import load
from .hub import disable
from .models import require
from .policies.registry import load_plugin


def main(argv=None):
    c = load(argv)
    disable(c)
    require(c, 'train')
    load_plugin(c).train(c)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
