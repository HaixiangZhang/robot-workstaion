import shutil

import pytest
from fastapi.testclient import TestClient

from ilbench.paths import CONFIG_DIR
from ilbench.server.app import create_app
from ilbench.server.jobs.runner import Runner
from ilbench.server.jobs.store import JobStore
from ilbench.server.services import config_editor_service
from ilbench.server.services.config_service import resolve
from ilbench.server.services.job_service import JobService


@pytest.fixture
def client(tmp_path, monkeypatch):
    configs = tmp_path / 'configs'
    shutil.copytree(CONFIG_DIR, configs)
    monkeypatch.setattr(config_editor_service, 'CONFIG_DIR', configs)
    monkeypatch.setattr(config_editor_service, 'BACKUP_DIR', tmp_path / 'backups')
    service = JobService(store=JobStore(tmp_path / 'jobs'), runner=Runner())
    return TestClient(create_app(service))


def test_workspace_maps_sources(client):
    data = client.get('/api/config/workspace', params={'policy': 'bc'}).json()
    params = {item['path']: item for item in data['params']}

    port = params['robot.args.port']
    assert port['file'] == 'configs/robot/dm_follower.yaml'
    assert port['local_path'] == 'args.port'
    assert port['line'] == 4
    assert port['value'] == '/dev/com-7-tty'
    assert port['shared'] is True

    assert params['train.steps']['file'] == 'configs/train/bc.yaml'
    assert params['train.steps']['shared'] is False
    assert params['inference.execute']['protected'] is True

    files = {item['path']: item for item in data['files']}
    assert 'configs/config.yaml' in files
    assert files['configs/config.yaml']['content'].startswith('defaults:')
    assert len(files['configs/config.yaml']['hash']) == 64


def test_workspace_matches_runtime_loader():
    for name in ('act', 'bc', 'pi05'):
        assert config_editor_service.workspace(name)['config'] == resolve(name)[0]


def test_patch_preserves_comments(client):
    path = 'configs/robot/dm_follower.yaml'
    content = (CONFIG_DIR / 'robot' / 'dm_follower.yaml').read_text()
    response = client.post(
        '/api/config/patch',
        json={'file': path, 'path': 'args.baudrate', 'value': 1000000, 'content': content},
    )
    assert response.status_code == 200
    updated = response.json()['content']
    assert 'baudrate: 1000000' in updated
    assert 'gripper_closed_pos: -5.23' in updated


def test_preview_reports_invalid_draft(client):
    content = (CONFIG_DIR / 'train' / 'bc.yaml').read_text()
    broken = content.replace('steps: 50000', 'steps: 0')

    ok = client.post('/api/config/preview', json={'policy': 'bc', 'files': {}}).json()
    assert ok['ok'] is True

    bad = client.post(
        '/api/config/preview',
        json={'policy': 'bc', 'files': {'configs/train/bc.yaml': broken}},
    ).json()
    assert bad['ok'] is False
    assert 'invalid training settings' in bad['error']


def test_save_writes_backup_and_detects_conflict(client, tmp_path):
    workspace = client.get('/api/config/workspace', params={'policy': 'bc'}).json()
    files = {item['path']: item for item in workspace['files']}
    target = files['configs/train/bc.yaml']
    updated = target['content'].replace('steps: 50000', 'steps: 1234')

    saved = client.post(
        '/api/config/save',
        json={
            'policy': 'bc',
            'files': [{'path': target['path'], 'content': updated, 'hash': target['hash']}],
        },
    )
    assert saved.status_code == 200
    assert saved.json()['config']['train']['steps'] == 1234
    assert (config_editor_service.CONFIG_DIR / 'train' / 'bc.yaml').read_text() == updated

    backup = (tmp_path / 'backups').glob('*/train/bc.yaml')
    assert next(backup).read_text() == target['content']

    conflict = client.post(
        '/api/config/save',
        json={
            'policy': 'bc',
            'files': [{'path': target['path'], 'content': updated, 'hash': target['hash']}],
        },
    )
    assert conflict.status_code == 409
    assert 'configs/train/bc.yaml' in conflict.json()['error']


def test_rejects_path_escape(client):
    response = client.post(
        '/api/config/patch',
        json={'file': '../secrets.yaml', 'path': 'a', 'value': 1},
    )
    assert response.status_code == 400
    assert '非法配置路径' in response.json()['error']


def test_impact(client):
    data = client.get('/api/config/impact', params={'path': 'configs/dataset/default.yaml'}).json()
    assert data['shared'] is True
    assert 'bc' in data['policies']
