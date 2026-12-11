import argparse
import importlib
import sys

COMMANDS = {
    'record': 'ilbench.data.record',
    'inspect': 'ilbench.data.inspect',
    'train': 'ilbench.train',
    'inference': 'ilbench.inference',
    'evaluate': 'ilbench.evaluate',
    'teleop': 'ilbench.hardware.dm_arm.teleop',
    'calibrate': 'ilbench.hardware.dm_arm.calibration',
    'reset': 'ilbench.hardware.dm_arm.reset',
    'hardware-check': 'ilbench.hardware.dm_arm.check',
    'gripper': 'ilbench.hardware.dm_arm.gripper',
}


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(prog='ilbench', description='Robot Learning Studio CLI')
    parser.add_argument('command', choices=[*COMMANDS, 'studio'])
    parser.add_argument('args', nargs=argparse.REMAINDER)
    parsed = parser.parse_args(args)

    if parsed.command == 'studio':
        from ilbench.server.app import main as studio_main

        studio_main()
        return 0

    module = importlib.import_module(COMMANDS[parsed.command])
    return module.main(parsed.args)


if __name__ == '__main__':
    raise SystemExit(main())
