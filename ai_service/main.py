"""Run from the monorepo root: python -m uvicorn ai_service.main:app."""
from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from ai_service.config import settings
from ai_service.extraction import ExtractionError, extract
from ai_service.llm.groq_client import GroqClient
from ai_service.matching import lostfound, similar
from ai_service.schemas import ExtractionResponse, HealthResponse, MatchRequest, MatchResponse, SimilarRequest, SimilarResponse


def error(status, code, message, details=None):
    content = {'error': {'code': code, 'message': message}, 'source': 'local'}
    if details is not None:
        content['error']['details'] = details
    return JSONResponse(status_code=status, content=content)


class BodyLimitMiddleware:
    """Bound requests before multipart parsing, including chunked bodies."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        limit = settings.uploads['max_bytes'] + settings.limits['multipart_overhead_bytes'] if scope['path'] == '/extract' else settings.limits['json_body_bytes']
        # Spool bounded raw bodies, avoiding an extra 50 MB in-memory copy.
        from tempfile import SpooledTemporaryFile
        with SpooledTemporaryFile(max_size=1024 * 1024) as body:
            size = 0
            while True:
                message = await receive()
                if message['type'] == 'http.disconnect':
                    return
                chunk = message.get('body', b'')
                size += len(chunk)
                if size > limit:
                    return await error(413, 'BODY_TOO_LARGE', 'Request exceeds the configured size limit.')(scope, receive, send)
                body.write(chunk)
                if not message.get('more_body', False):
                    break
            body.seek(0)
            finished = False
            async def replay():
                nonlocal finished
                if finished:
                    return await receive()
                chunk = body.read(65536)
                more = body.tell() < size
                finished = not more
                return {'type': 'http.request', 'body': chunk, 'more_body': more}
            return await self.app(scope, replay, send)


def create_app(*, api_key=None, transport=None):
    @asynccontextmanager
    async def lifespan(application):
        from ai_service.integrity import models
        await run_in_threadpool(models)
        async with GroqClient(api_key=api_key, transport=transport) as client:
            application.state.groq = client
            yield

    application = FastAPI(title='UniSphere AI Service', version='0.2.0', lifespan=lifespan,
                          description='P2 local text extraction/matching and optional Groq duplicate judgment. No trained models yet.')
    application.add_middleware(BodyLimitMiddleware)
    demo_origin = os.environ.get('DEMO_CORS_ORIGIN', '')
    if demo_origin in ('http://localhost:3000', 'http://127.0.0.1:3000'):
        application.add_middleware(CORSMiddleware, allow_origins=[demo_origin],
                                   allow_methods=['GET', 'POST', 'OPTIONS'],
                                   allow_headers=['Content-Type'])

    @application.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Exclude raw input and exception context to avoid leaking document contents.
        details = [{'location': list(e['loc']), 'message': e['msg'], 'type': e['type']} for e in exc.errors()]
        return error(422, 'VALIDATION_ERROR', 'Request validation failed.', details)

    @application.exception_handler(HTTPException)
    async def http_error(request, exc):
        return error(exc.status_code, 'HTTP_ERROR', str(exc.detail))

    @application.exception_handler(Exception)
    async def unexpected_error(request, exc):
        return error(500, 'INTERNAL_ERROR', 'The AI service could not complete this request.')

    @application.get('/health', response_model=HealthResponse)
    async def health(request: Request):
        return HealthResponse(groq_available=request.app.state.groq.available, models_loaded=['integrity', 'subject'])

    @application.post('/extract', response_model=ExtractionResponse)
    async def extract_file(file: UploadFile = File(...)):
        try:
            data = await file.read(settings.uploads['max_bytes'] + 1)
            if len(data) > settings.uploads['max_bytes']:
                return error(413, 'FILE_TOO_LARGE', 'File exceeds the configured upload limit.')
            return await run_in_threadpool(extract, file.filename, data)
        except ExtractionError as exc:
            return error(422, 'EXTRACTION_ERROR', str(exc))
        finally:
            await file.close()

    @application.post('/lostfound/match', response_model=MatchResponse)
    async def match_lostfound(payload: MatchRequest):
        return await run_in_threadpool(lostfound, payload)

    @application.post('/doubts/similar', response_model=SimilarResponse)
    async def match_doubts(payload: SimilarRequest, request: Request):
        return await similar(payload, request.app.state.groq)

    from ai_service.planner import install_routes
    install_routes(application)
    from ai_service.study_tools import install_routes as install_study_tools
    install_study_tools(application)
    from ai_service.integrity import install_routes as install_integrity
    install_integrity(application)
    return application


app = create_app()
