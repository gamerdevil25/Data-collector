from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_answer import router as answer_router
from app.api.routes_admin import router as admin_router
from app.api.routes_health import router as health_router
from app.api.routes_ingest import router as ingest_router
from app.api.routes_search import router as search_router
from app.api.routes_sources import router as sources_router

app = FastAPI(title="Intelligent Data Collector")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(answer_router, prefix="/chat", tags=["chat"])
app.include_router(ingest_router, prefix="/ingest", tags=["ingest"])
app.include_router(search_router, prefix="/search", tags=["search"])
app.include_router(admin_router, prefix="/admin", tags=["admin"])
app.include_router(sources_router, prefix="/sources", tags=["sources"])
