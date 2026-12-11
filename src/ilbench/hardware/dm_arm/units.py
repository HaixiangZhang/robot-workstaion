def map_range(value: float, in_min: float, in_max: float, out_min: float, out_max: float) -> float:
    return (value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min


def gripper_to_unit(position: float, open_pos: float, closed_pos: float) -> float:
    """电机原始位置映射到 [0, 1]，0 为张开，1 为闭合。"""
    return map_range(position, open_pos, closed_pos, 0.0, 1.0)


def unit_to_gripper(value: float, open_pos: float, closed_pos: float) -> float:
    """[0, 1] 夹爪指令映射回电机原始位置。"""
    return map_range(value, 0.0, 1.0, open_pos, closed_pos)
