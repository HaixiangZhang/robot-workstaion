import json
from pathlib import Path

from ...paths import PROJECT_ROOT


def tail(path: Path, limit: int = 60000) -> str:
    if not path.exists():
        return ''
    with path.open('rb') as file:
        file.seek(max(0, path.stat().st_size - limit))
        return file.read().decode(errors='replace')


def metrics(output: Path) -> list[dict]:
    path = output / 'metrics.jsonl'
    if not path.exists():
        return []
    result = []
    for line in path.read_text().splitlines():
        try:
            result.append(json.loads(line))
        except ValueError:
            pass
    return result


def artifacts(output: Path, limit: int = 300) -> list[str]:
    if not output.exists():
        return []
    result = []
    for path in output.rglob('*'):
        if path.is_file():
            try:
                result.append(str(path.relative_to(PROJECT_ROOT)))
            except ValueError:
                result.append(str(path))
    return result[:limit]
