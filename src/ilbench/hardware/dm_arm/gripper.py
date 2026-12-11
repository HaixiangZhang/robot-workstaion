import argparse
import sys

from ...config import load
from .params import gripper_command_path

COMMANDS = ("open", "close", "toggle")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(description="向采集进程发送 DM 夹爪命令")
    parser.add_argument("command", choices=COMMANDS)
    opts, overrides = parser.parse_known_args(argv)
    c = load(overrides)
    path = gripper_command_path(c)
    if path is None:
        raise ValueError("record.gripper_command_file 未配置，无法发送夹爪命令")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(opts.command + "\n")
    print(f"{opts.command} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
