import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from ..deps import get_jobs, get_stream
from ..services.job_service import JobService, build_command, open_terminal
from ...stream.service import StreamService
from .schemas import CommandRequest, GripperRequest, LaunchRequest, StopRequest

router = APIRouter(tags=['jobs'])


@router.get('/jobs')
def list_jobs(service: JobService = Depends(get_jobs)):
    return service.list()


@router.get('/jobs/{ident}')
def get_job(ident: str, service: JobService = Depends(get_jobs)):
    try:
        return service.detail(ident)
    except FileNotFoundError as exc:
        raise HTTPException(404, 'job not found') from exc


@router.get('/detail')
def detail(id: str, service: JobService = Depends(get_jobs)):
    return get_job(id, service)


@router.post('/launch')
def launch(
    body: LaunchRequest,
    service: JobService = Depends(get_jobs),
    stream: StreamService = Depends(get_stream),
):
    if body.action == 'record':
        stream.stop()
    return service.launch(body.action, body.policy, body.overrides, body.trials, body.confirm)


@router.post('/command')
def command(body: CommandRequest):
    argv, display = build_command(body.action, body.policy, body.overrides, body.trials)
    return {'argv': argv, 'display': display}


@router.post('/terminal')
def terminal(body: CommandRequest):
    argv, display = build_command(body.action, body.policy, body.overrides, body.trials)
    return {'ok': True, 'terminal': open_terminal(argv), 'display': display}


@router.post('/stop')
def stop(body: StopRequest, service: JobService = Depends(get_jobs)):
    try:
        service.stop(body.id)
    except KeyError as exc:
        raise HTTPException(404, 'job not running') from exc
    return {'ok': True}


@router.post('/jobs/{ident}/stop')
def stop_job(ident: str, service: JobService = Depends(get_jobs)):
    return stop(StopRequest(id=ident), service)


@router.post('/jobs/{ident}/gripper')
def gripper(ident: str, body: GripperRequest, service: JobService = Depends(get_jobs)):
    try:
        return service.set_gripper(ident, body.command)
    except FileNotFoundError as exc:
        raise HTTPException(404, 'job not found') from exc


@router.get('/jobs/{ident}/logs')
async def stream_logs(ident: str, offset: int = 0, service: JobService = Depends(get_jobs)):
    try:
        service.get(ident)
    except FileNotFoundError as exc:
        raise HTTPException(404, 'job not found') from exc

    async def events():
        current = max(0, offset)
        while True:
            log = service.store.folder(ident) / 'console.log'
            if log.exists():
                data = log.read_bytes()
                if len(data) > current:
                    chunk = data[current:].decode(errors='replace')
                    current = len(data)
                    yield 'data: ' + json.dumps({'chunk': chunk}, ensure_ascii=False) + '\n\n'
            job = service.get(ident)
            if job['status'] != 'running':
                yield 'event: end\ndata: ' + json.dumps({'status': job['status']}, ensure_ascii=False) + '\n\n'
                break
            await asyncio.sleep(0.8)

    return StreamingResponse(
        events(),
        media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )
