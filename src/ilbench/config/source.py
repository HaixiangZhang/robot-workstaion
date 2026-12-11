"""YAML 源码读写：保留注释、引号和缩进，并给出每个节点的行列号。"""

from dataclasses import dataclass
from io import StringIO
from typing import Any, Iterator, Sequence

from ruamel.yaml import YAML


def _yaml() -> YAML:
    yaml = YAML(typ='rt')
    yaml.preserve_quotes = True
    yaml.width = 4096
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.representer.add_representer(
        type(None),
        lambda representer, _: representer.represent_scalar('tag:yaml.org,2002:null', 'null'),
    )
    return yaml


def parse(text: str):
    return _yaml().load(text)


def dump(data) -> str:
    stream = StringIO()
    _yaml().dump(data, stream)
    return stream.getvalue()


@dataclass(frozen=True)
class Node:
    path: tuple[str, ...]
    value: Any
    kind: str
    line: int
    column: int


def kind_of(value) -> str:
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, (int, float)):
        return 'number'
    if value is None:
        return 'null'
    if isinstance(value, str):
        return 'string'
    if isinstance(value, list):
        return 'list'
    if isinstance(value, dict):
        return 'map'
    return 'string'


def _position(node, key) -> tuple[int, int]:
    lc = getattr(node, 'lc', None)
    if lc is None:
        return 0, 0
    try:
        line, column = lc.item(key) if isinstance(node, list) else lc.value(key)
    except (AttributeError, KeyError, IndexError, TypeError):
        return 0, 0
    return int(line), int(column)


def key_position(data, key) -> tuple[int, int]:
    line, column = _position(data, key)
    return line + 1, column + 1


def nodes(data, prefix: tuple[str, ...] = ()) -> Iterator[Node]:
    """遍历映射/序列，返回每个节点的 1-based 行列号和标量值。"""
    if isinstance(data, dict):
        for key, value in data.items():
            path = prefix + (str(key),)
            line, column = _position(data, key)
            yield Node(path, None if isinstance(value, (dict, list)) else value, kind_of(value), line + 1, column + 1)
            if isinstance(value, (dict, list)):
                yield from nodes(value, path)
    elif isinstance(data, list):
        for index, value in enumerate(data):
            path = prefix + (str(index),)
            line, column = _position(data, index)
            yield Node(path, None if isinstance(value, (dict, list)) else value, kind_of(value), line + 1, column + 1)
            if isinstance(value, (dict, list)):
                yield from nodes(value, path)


def patch(text: str, path: Sequence[str], value) -> str:
    """把 path 指向的标量改为 value，返回保留注释的新文本。"""
    data = parse(text)
    if not isinstance(data, (dict, list)):
        raise ValueError('YAML 根节点不是映射或序列')
    node = data
    for part in path[:-1]:
        try:
            node = node[int(part)] if isinstance(node, list) else node[part]
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise ValueError('找不到配置路径：' + '.'.join(path)) from exc
    last = path[-1]
    try:
        if isinstance(node, list):
            node[int(last)] = value
        else:
            if last not in node:
                raise KeyError(last)
            node[last] = value
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise ValueError('找不到配置路径：' + '.'.join(path)) from exc
    return dump(data)
