from ilbench.server.jobs.store import JobStore


def test_store_roundtrip(tmp_path):
    store = JobStore(tmp_path / 'jobs')
    job = {
        'id': 'abc123',
        'action': 'train',
        'policy': 'bc',
        'status': 'running',
        'created': 1.0,
        'command': ['python', '-m', 'ilbench.train'],
        'output': 'var/jobs/abc123/output',
    }
    store.write(job)
    assert store.read('abc123') == job
    assert store.all()[0]['id'] == 'abc123'


def test_invalid_job_ids(tmp_path):
    store = JobStore(tmp_path / 'jobs')
    for value in ('', '.', '..', '../x', 'a/b'):
        try:
            store.folder(value)
        except ValueError:
            continue
        raise AssertionError(f'accepted invalid id: {value!r}')
