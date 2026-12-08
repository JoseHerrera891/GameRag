"""API de GameRAG. Ejecutar con: uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.busqueda import modelo_clip, modelo_texto
from app.db import get_db
from app.routes import rag, search, users


@asynccontextmanager
async def inicio(app):
    # Carga los modelos al arrancar para que la primera consulta no sea lenta.
    modelo_texto().encode("calentamiento")
    modelo_clip().encode("calentamiento")
    yield


app = FastAPI(title="GameRAG", description="Búsqueda semántica y RAG sobre videojuegos con MongoDB Atlas",
              version="1.0", lifespan=inicio)
app.include_router(search.router)
app.include_router(rag.router)
app.include_router(users.router)


@app.get("/health", tags=["estado"])
def health():
    db = get_db()
    db.command("ping")
    return {"estado": "ok", "base": db.name,
            "colecciones": {c: db[c].estimated_document_count() for c in sorted(db.list_collection_names())}}
