"""配置中心：把 configs/ 下的 YAML 组合成可定位、可编辑的源码视图。"""

import hashlib
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from ...config import source
from ...config.loader import validate
from ...paths import CONFIG_DIR, VAR_DIR

BACKUP_DIR = VAR_DIR / 'config-backups'
PROTECTED_PATHS = {'policy.name', 'policy.plugin', 'backend.train_command', 'inference.execute'}
PROTECTED_PREFIXES = tuple(path + '.' for path in PROTECTED_PATHS)
GROUP_CHARS = frozenset('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-')


class ConfigConflict(RuntimeError):
    def __init__(self, paths):
        self.paths = list(paths)
        super().__init__('配置文件已被其他修改：' + ', '.join(self.paths))


def policies():
    return sorted(path.stem for path in (CONFIG_DIR / 'policy').glob('*.yaml'))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _rel(path: str) -> str:
    raw = str(path).strip().replace('\\', '/')
    if raw.startswith('configs/'):
        raw = raw[len('configs/'):]
    candidate = Path(raw)
    if not raw or candidate.is_absolute() or '..' in candidate.parts:
        raise ValueError('非法配置路径：' + str(path))
    if candidate.suffix not in {'.yaml', '.yml'}:
        raise ValueError('只允许编辑 configs/ 下的 YAML：' + str(path))
    root = CONFIG_DIR.resolve()
    target = (CONFIG_DIR / candidate).resolve()
    if not target.is_relative_to(root):
        raise ValueError('非法配置路径：' + str(path))
    if not target.is_file():
        raise ValueError('配置文件不存在：' + str(path))
    return target.relative_to(root).as_posix()


def _check_group(name) -> None:
    if not set(str(name)) <= GROUP_CHARS:
        raise ValueError('非法的配置组：' + str(name))


def _read(rel: str, drafts: dict[str, str]):
    text = drafts.get(rel)
    if text is None:
        path = CONFIG_DIR / rel
        if not path.is_file():
            raise ValueError('缺少配置文件：configs/' + rel)
        text = path.read_text()
    try:
        data = source.parse(text)
    except Exception as exc:
        raise ValueError(f'configs/{rel}: YAML 解析失败：{exc}') from exc
    if not isinstance(data, dict):
        raise ValueError(f'configs/{rel}: 根节点必须是映射')
    return data


def _put(items: list, item) -> None:
    for index, current in enumerate(items):
        if current[0] == item[0]:
            items[index] = item
            return
    items.append(item)


def _compose(policy: str, drafts: dict[str, str]):
    """按 loader 的规则组合配置，返回 (config, [(key, rel, data, at_root)])。"""
    root_data = _read('config.yaml', drafts)
    entries = [(key, 'config.yaml', root_data, True) for key in root_data if key != 'defaults']
    config = {key: _plain(root_data[key]) for key in root_data if key != 'defaults'}

    groups = [
        (key, str(value))
        for entry in root_data.get('defaults') or []
        if isinstance(entry, dict)
        for key, value in entry.items()
    ]
    names = dict(groups)
    chosen = policy or names.get('policy')
    if 'policy' in names and chosen:
        groups = [(key, chosen if key == 'policy' else value) for key, value in groups]

    for key, name in groups:
        _check_group(name)
        rel = f'{key}/{name}.yaml'
        data = _read(rel, drafts)
        children = []
        for entry in data.pop('defaults', []) or []:
            if not isinstance(entry, dict):
                continue
            for child, child_name in entry.items():
                child_key = child.split('@')[0].strip('/')
                _check_group(child_name)
                children.append((child_key, f'{child_key}/{child_name}.yaml'))
        for child_key, child_rel in children:
            child_data = _read(child_rel, drafts)
            config[child_key] = _plain(child_data)
            _put(entries, (child_key, child_rel, child_data, False))
        config[key] = _plain(data)
        _put(entries, (key, rel, data, False))
    return config, entries


def _plain(value):
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def _tag(key: str) -> str:
    if key in {'policy', 'processor', 'backend'}:
        return 'policy'
    if key in {'train', 'inference'}:
        return 'tune'
    return 'shared'


def _protected(path: str) -> bool:
    return path in PROTECTED_PATHS or path.startswith(PROTECTED_PREFIXES)


def _param(rel: str, full: tuple[str, ...], local: tuple[str, ...], node: source.Node, usage) -> dict:
    path = '.'.join(full)
    used_by = usage.get(rel, [])
    return {
        'path': path,
        'file': 'configs/' + rel,
        'local_path': '.'.join(local),
        'line': node.line,
        'column': node.column,
        'value': node.value,
        'kind': node.kind,
        'tag': _tag(full[0]),
        'editable': not _protected(path),
        'protected': _protected(path),
        'shared': len(used_by) > 1,
        'used_by': used_by,
    }


def _collect(entries, usage) -> list[dict]:
    params = []
    for key, rel, data, at_root in entries:
        value = data[key] if at_root else data
        if not isinstance(value, (dict, list)):
            line, column = source.key_position(data, key)
            node = source.Node((key,) if at_root else (), value, source.kind_of(value), line, column)
            params.append(_param(rel, (key,), (key,) if at_root else (), node, usage))
            continue
        for node in source.nodes(value):
            if at_root:
                local = (key,) + node.path
                params.append(_param(rel, local, local, node, usage))
            else:
                params.append(_param(rel, (key,) + node.path, node.path, node, usage))
    return params


def _usage() -> dict[str, list[str]]:
    usage: dict[str, list[str]] = {}
    for name in policies():
        _, entries = _compose(name, {})
        for _, rel, _, _ in entries:
            used = usage.setdefault(rel, [])
            if name not in used:
                used.append(name)
    return usage


def _file_entry(rel: str, drafts: dict[str, str]) -> dict:
    disk = (CONFIG_DIR / rel).read_text()
    return {
        'path': 'configs/' + rel,
        'name': rel,
        'content': drafts.get(rel, disk),
        'hash': _sha(disk),
    }


def workspace(policy: str) -> dict:
    names = policies()
    if policy not in names:
        raise ValueError('未知策略：' + policy)
    config, entries = _compose(policy, {})
    usage = _usage()
    rels = []
    for _, rel, _, _ in entries:
        if rel not in rels:
            rels.append(rel)
    return {
        'policy': policy,
        'policies': names,
        'config': config,
        'params': _collect(entries, usage),
        'files': [_file_entry(rel, {}) for rel in rels],
    }


def _drafts(files: dict[str, str] | None) -> dict[str, str]:
    drafts = {}
    for path, content in (files or {}).items():
        if not isinstance(content, str):
            raise ValueError('文件内容必须是文本：' + str(path))
        drafts[_rel(path)] = content
    return drafts


def preview(policy: str, files: dict[str, str] | None = None) -> dict:
    config, entries = _compose(policy, _drafts(files))
    validate(config)
    return {'config': config, 'params': _collect(entries, _usage())}


def patch(file: str, path: str, value, content: str | None = None) -> dict:
    rel = _rel(file)
    text = content if content is not None else (CONFIG_DIR / rel).read_text()
    parts = [part for part in str(path).split('.') if part]
    if not parts:
        raise ValueError('缺少参数路径')
    updated = source.patch(text, parts, value)
    line, column = _locate(updated, parts)
    return {'content': updated, 'line': line, 'column': column}


def _locate(text: str, parts: list[str]) -> tuple[int, int]:
    data = source.parse(text)
    node = data
    for part in parts:
        node = node[int(part)] if isinstance(node, list) else node[part]
    if isinstance(node, (dict, list)):
        return 0, 0
    parent = data
    for part in parts[:-1]:
        parent = parent[int(part)] if isinstance(parent, list) else parent[part]
    last = int(parts[-1]) if isinstance(parent, list) else parts[-1]
    return source.key_position(parent, last)


def _backup(entries) -> Path:
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    folder = BACKUP_DIR / stamp
    suffix = 1
    while folder.exists():
        folder = BACKUP_DIR / f'{stamp}-{suffix}'
        suffix += 1
    for rel, _ in entries:
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(CONFIG_DIR / rel, target)
    return folder


def _write(rel: str, content: str) -> None:
    target = CONFIG_DIR / rel
    handle, temp = tempfile.mkstemp(dir=target.parent, prefix='.config-', suffix='.yaml')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            stream.write(content)
        os.replace(temp, target)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def save(policy: str, files) -> dict:
    if not files:
        raise ValueError('没有需要保存的文件')
    entries = []
    conflicts = []
    for item in files:
        rel = _rel(item.path)
        disk = (CONFIG_DIR / rel).read_text()
        if _sha(disk) != item.hash:
            conflicts.append('configs/' + rel)
        data = source.parse(item.content)
        if not isinstance(data, dict):
            raise ValueError(f'configs/{rel}: 根节点必须是映射')
        entries.append((rel, item.content))
    if conflicts:
        raise ConfigConflict(conflicts)

    drafts = dict(entries)
    config, _ = _compose(policy, drafts)
    validate(config)
    backup = _backup(entries)
    for rel, content in entries:
        _write(rel, content)
    return {
        'policy': policy,
        'config': config,
        'backup': str(backup),
        'files': [{'path': 'configs/' + rel, 'hash': _sha(content)} for rel, content in entries],
    }


def impact(file: str) -> dict:
    rel = _rel(file)
    used = _usage().get(rel, [])
    return {'path': 'configs/' + rel, 'policies': used, 'shared': len(used) > 1}
