import argparse
import sys
import time

from ... import hub
from ...config import load
from .params import preflight_ports
from .robot import DMFollower
from .runtime import follower_config, leader_config
from .teleoperator import DMLeader


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(description="DM 主从臂遥操作")
    parser.add_argument("--freq", type=float, default=None, help="控制频率 Hz")
    parser.add_argument("--duration", type=float, default=None, help="运行时长秒，默认一直运行")
    opts, overrides = parser.parse_known_args(argv)
    c = load(overrides)
    hub.disable(c)
    preflight_ports(c)

    freq = float(opts.freq or c.teleoperator.get("freq", 200.0))
    period = 1.0 / freq
    leader = DMLeader(leader_config(c))
    follower = DMFollower(follower_config(c, with_cameras=False))
    started = time.time()
    try:
        print(f"connecting leader on {c.teleoperator.args.port}")
        leader.connect()
        print(f"connecting follower on {c.robot.args.port}")
        follower.connect()
        print(f"teleoperation running at {freq:.0f} Hz; Ctrl+C to stop")
        last_report = 0.0
        last_skip = 0.0
        while True:
            loop_start = time.time()
            now = loop_start
            if opts.duration is not None and loop_start - started >= opts.duration:
                break
            action = leader.get_action()
            try:
                follower.send_action(action)
            except ValueError as exc:
                # 安全限位拒绝的动作不发送，机械臂保持在上一个安全目标。
                if now - last_skip >= 1.0:
                    print(f"skip unsafe action: {exc}")
                    last_skip = now
            if now - last_report >= 1.0:
                joints = " ".join(
                    f"{name}={action[f'{name}.pos']:+.2f}" for name in ("joint_1", "joint_2", "joint_3")
                )
                print(f"{joints} gripper={action['gripper.pos']:.2f}")
                last_report = now
            sleep_time = period - (time.time() - loop_start)
            if sleep_time > 0:
                time.sleep(sleep_time)
    except KeyboardInterrupt:
        print("\nstopping teleoperation")
    finally:
        follower.disconnect()
        leader.disconnect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
