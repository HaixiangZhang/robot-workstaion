import os
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from ...paths import PROJECT_ROOT, resolve_path
from ..jobs.logs import artifacts, metrics, tail
from ..jobs.runner import Runner
from ..jobs.store import JobStore
from .config_service import resolve

MODULES = {
    'record': 'ilbench.data.record',
    'inspect': 'ilbench.data.inspect',
    'train': 'ilbench.train',
    'inference': 'ilbench.inference',
    'evaluate': 'ilbench.evaluate',
}

TERMINALS = ('x-terminal-emulator', 'gnome-terminal', 'konsole', 'xterm')


def build_command(action: str, policy: str = 'bc', overrides: dict | None = None,
                  trials: str | None = None) -> tuple[list[str], str]:
    if action == 'evaluate':
        if not trials:
            raise ValueError('trials path is required')
        args = [str(Path(trials).expanduser().resolve())]
    else:
        _, args = resolve(policy, overrides)
    argv = [sys.executable, '-u', '-m', MODULES[action], *args]
    display = ' '.join(['ilbench', action, *(shlex.quote(arg) for arg in args)])
    return argv, display


def open_terminal(argv: list[str]) -> str:
    for name in TERMINALS:
        path = shutil.which(name)
        if not path:
            continue
        command = (
            f'cd {shlex.quote(str(PROJECT_ROOT))} && '
            f'PYTHONPATH=src {shlex.join(argv)}; exec bash'
        )
        subprocess.Popen(
            [path, '--' if name == 'gnome-terminal' else '-e', 'bash', '-lc', command],
            cwd=PROJECT_ROOT,
            env={**os.environ, 'PYTHONPATH': 'src'},
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return name
    raise ValueError('未找到可用终端，请安装 x-terminal-emulator、gnome-terminal、konsole 或 xterm。')


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


class JobService:
    def __init__(self, store: JobStore | None = None, runner: Runner | None = None):
        self.store = store or JobStore()
        self.runner = runner or Runner()

    def list(self) -> list[dict]:
        result = []
        for job in self.store.all():
            if job['status'] == 'running' and not self.runner.is_active(job['id']):
                job['status'] = 'interrupted'
            result.append(job)
        return result

    def get(self, ident: str) -> dict:
        job = self.store.read(ident)
        if job['status'] == 'running' and not self.runner.is_active(ident):
            job['status'] = 'interrupted'
        return job

    def launch(self, action: str, policy: str = 'bc', overrides: dict | None = None,
               trials: str | None = None, confirm: bool = False) -> dict:
        if action == 'record' and not confirm:
            raise ValueError('Confirm real hardware recording first')
        if action == 'evaluate' and not trials:
            raise ValueError('trials path is required')

        _, args = resolve(policy, overrides)
        ident = uuid.uuid4().hex[:12]
        folder = self.store.folder(ident)
        folder.mkdir(parents=True, exist_ok=True)
        output = folder / 'output'
        args = [arg for arg in args if not arg.startswith('logging.output=')]
        args.append('logging.output=' + _relative(output))
        gripper = None
        if action == 'record':
            # 每个采集任务独立一个夹爪命令文件，Web 按钮写文件，驱动侧轮询执行。
            gripper_path = folder / 'gripper.txt'
            gripper_path.write_text('open\n')
            gripper = _relative(gripper_path)
            args = [
                arg for arg in args if not arg.startswith('record.gripper_command_file=')
            ]
            args.append('record.gripper_command_file=' + gripper)
        if action == 'evaluate':
            args = [str(Path(trials).expanduser().resolve())]

        job = {
            'id': ident,
            'action': action,
            'policy': policy,
            'status': 'running',
            'created': time.time(),
            'command': [sys.executable, '-u', '-m', MODULES[action], *args],
            'output': _relative(output),
            'gripper': gripper,
        }
        self.store.write(job)

        def on_exit(current: dict, code: int) -> None:
            current['status'] = 'stopped' if code < 0 else ('completed' if code == 0 else 'failed')
            current['returncode'] = code
            self.store.write(current)

        try:
            self.runner.start(job, folder, on_exit)
        except Exception:
            job['status'] = 'failed'
            self.store.write(job)
            raise
        return job

    def stop(self, ident: str) -> None:
        self.runner.stop(ident)

    def set_gripper(self, ident: str, command: str) -> dict:
        if command not in ('open', 'close', 'toggle'):
            raise ValueError('unsupported gripper command: ' + command)
        job = self.get(ident)
        path = job.get('gripper')
        if not path:
            raise ValueError('该任务没有夹爪命令通道，仅数据采集任务支持夹爪控制')
        target = resolve_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(command + '\n')
        return {'ok': True, 'command': command, 'file': path}

    def detail(self, ident: str) -> dict:
        job = self.get(ident)
        folder = self.store.folder(ident)
        output = resolve_path(job['output'])
        return {
            'job': job,
            'log': tail(folder / 'console.log'),
            'metrics': metrics(output),
            'artifacts': artifacts(output),
        }
