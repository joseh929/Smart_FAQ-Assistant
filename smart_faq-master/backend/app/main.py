from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.whatsapp import whatsapp_router
from app.api.voice import voice_router
from app.core.grammar import load_grammar
from app.core.responses import get_response
from app.services.speech import load_whisper


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_grammar()
    get_response("admission")
    load_whisper()
    yield


app = FastAPI(
    title="Smart Grammar-Based FAQ Assistant",
    description="DeKUT School of Computer Science & IT - FAQ Assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["queries"])
app.include_router(voice_router, prefix="/api/v1", tags=["voice"])
app.include_router(whatsapp_router, prefix="/api/v1", tags=["whatsapp"])


@app.get("/health")
def health_check():
    return {"status": "ok"}
