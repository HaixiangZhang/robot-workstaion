import json
from pathlib import Path

from ...paths import JOBS_DIR


class JobStore:
    def __init__(self, root: Path | None = None):
        self.root = Path(root or JOBS_DIR)
        self.root.mkdir(parents=True, exist_ok=True)

    def folder(self, ident: str) -> Path:
        if not ident or ident in ('.', '..') or '/' in ident or '\\' in ident:
            raise ValueError('invalid job id')
        return self.root / ident

    def write(self, job: dict) -> None:
        folder = self.folder(job['id'])
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / 'job.json'
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(job, ensure_ascii=False, indent=2))
        tmp.replace(path)

    def read(self, ident: str) -> dict:
        return json.loads((self.folder(ident) / 'job.json').read_text())

    def all(self) -> list[dict]:
        jobs = []
        for path in self.root.glob('*/job.json'):
            jobs.append(json.loads(path.read_text()))
        return sorted(jobs, key=lambda job: job['created'], reverse=True)
