import os
import signal
import subprocess
import threading
from pathlib import Path

from ...paths import PROJECT_ROOT


class Runner:
    def __init__(self):
        self._active: dict[str, subprocess.Popen] = {}
        self._lock = threading.RLock()

    def start(self, job: dict, folder: Path, on_exit) -> None:
        with self._lock:
            if self._active:
                raise ValueError('Another job is running; stop or wait first')
            env = dict(os.environ)
            env['PYTHONPATH'] = str(PROJECT_ROOT / 'src') + os.pathsep + env.get('PYTHONPATH', '')
            with (folder / 'console.log').open('w') as log:
                process = subprocess.Popen(
                    job['command'],
                    cwd=PROJECT_ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env=env,
                    start_new_session=True,
                    stdin=subprocess.DEVNULL,
                )
            self._active[job['id']] = process
        threading.Thread(target=self._wait, args=(job, process, on_exit), daemon=True).start()

    def _wait(self, job: dict, process: subprocess.Popen, on_exit) -> None:
        code = process.wait()
        with self._lock:
            self._active.pop(job['id'], None)
        on_exit(job, code)

    def stop(self, ident: str) -> None:
        with self._lock:
            process = self._active.get(ident)
            if process is None:
                raise KeyError(ident)
            os.killpg(process.pid, signal.SIGTERM)

    def is_active(self, ident: str) -> bool:
        with self._lock:
            return ident in self._active
