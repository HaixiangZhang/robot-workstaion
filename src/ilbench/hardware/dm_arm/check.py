import argparse
import sys

from lerobot.motors.dynamixel import DynamixelMotorsBus

from ...config import load
from .can import MotorBus, MotorParam
from .robot import follower_motors
from .teleoperator import leader_motors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(description="DM 机械臂只读硬件检查")
    parser.add_argument("--side", choices=("all", "leader", "follower"), default="all")
    opts, overrides = parser.parse_known_args(argv)
    c = load(overrides)
    if opts.side in ("all", "follower"):
        check_follower(c)
    if opts.side in ("all", "leader"):
        check_leader(c)
    return 0


def check_follower(config) -> None:
    bus = MotorBus(config.robot.args.port, int(config.robot.args.baudrate))
    print(f"[follower] {config.robot.args.port}")
    try:
        bus.connect()
        for name, motor in follower_motors().items():
            bus.add_motor(motor)
            for _ in range(3):
                bus.refresh_motor_status(motor)
            mode = bus.read_motor_param(motor, MotorParam.CTRL_MODE)
            status = "OK" if mode is not None else "NO RESPONSE"
            print(f"  {name:<8} id=0x{motor.slave_id:02X} type={motor.motor_type.name:<8} {status}")
    finally:
        bus.close()


def check_leader(config) -> None:
    args = config.teleoperator.args
    bus = DynamixelMotorsBus(
        port=args.port,
        motors=leader_motors(bool(args.has_gripper)),
    )
    print(f"[leader] {args.port}")
    try:
        bus.connect(handshake=False)
        bus.set_baudrate(int(args.baudrate))
        positions = bus.sync_read("Present_Position", normalize=False)
        for name, value in positions.items():
            print(f"  {name:<8} present={value}")
    finally:
        if bus.is_connected:
            bus.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
