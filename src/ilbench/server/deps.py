from fastapi import Request

from .services.job_service import JobService
from ..stream.service import StreamService


def get_jobs(request: Request) -> JobService:
    return request.app.state.jobs


def get_stream(request: Request) -> StreamService:
    service = getattr(request.app.state, 'stream', None)
    if service is None:
        service = StreamService.from_project_config()
        request.app.state.stream = service
    return service
