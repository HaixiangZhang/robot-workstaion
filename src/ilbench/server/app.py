import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..paths import PROJECT_ROOT
from .api import routes_config, routes_data, routes_jobs, routes_stream, routes_terminal
from .services.job_service import JobService

logger = logging.getLogger('ilbench.server')


def _static_dir() -> Path | None:
    env = os.environ.get('STUDIO_STATIC_DIR')
    candidates = [Path(env)] if env else [PROJECT_ROOT / 'web' / 'dist']
    for path in candidates:
        if path.is_dir():
            return path
    return None


def create_app(job_service: JobService | None = None) -> FastAPI:
    app = FastAPI(title='Robot Learning Studio', version='1.1.0')
    app.state.jobs = job_service or JobService()

    origins = [
        item.strip()
        for item in os.environ.get(
            'STUDIO_CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173'
        ).split(',')
        if item.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=['*'],
        allow_headers=['*'],
    )
    app.include_router(routes_config.router, prefix='/api')
    app.include_router(routes_data.router, prefix='/api')
    app.include_router(routes_jobs.router, prefix='/api')
    app.include_router(routes_stream.router, prefix='/api')
    app.include_router(routes_terminal.router, prefix='/api')

    @app.get('/api/health')
    def health():
        return {'ok': True}

    @app.exception_handler(ValueError)
    async def invalid_request(request: Request, exc: ValueError):
        return JSONResponse({'error': str(exc)}, status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return JSONResponse({'error': str(exc.detail)}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse({'error': 'Invalid request'}, status_code=422)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception('unhandled server error')
        return JSONResponse({'error': str(exc)}, status_code=500)

    static = _static_dir()
    if static is not None:
        root = static.resolve()

        @app.get('/{full_path:path}', include_in_schema=False)
        def serve_frontend(full_path: str):
            if full_path.startswith('api/'):
                raise HTTPException(404, 'not found')
            target = (root / full_path).resolve()
            if target.is_file() and target.is_relative_to(root):
                return FileResponse(target)
            index = root / 'index.html'
            if index.is_file():
                return FileResponse(index)
            raise HTTPException(404, 'not found')

    return app


app = create_app()


def main():
    import uvicorn

    port = int(os.environ.get('STUDIO_PORT', '8765'))
    print(f'Robot Learning Studio: http://127.0.0.1:{port}', flush=True)
    uvicorn.run(app, host='127.0.0.1', port=port)


if __name__ == '__main__':
    main()
