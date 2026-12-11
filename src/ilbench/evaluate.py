import json
import sys
from pathlib import Path


def summarize(rows):
    if not rows or any(type(row['success']) is not bool for row in rows):
        raise ValueError('explicit boolean trial outcomes required')
    return {'trials': len(rows), 'success_rate': sum(row['success'] for row in rows) / len(rows)}


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) != 1:
        raise SystemExit('usage: python -m ilbench.evaluate <trials.json>')
    print(json.dumps(summarize(json.loads(Path(args[0]).read_text())), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
