"""POST /rag: recupera chunks y genera una respuesta con el LLM citando las fuentes."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from groq import APIError
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError

from app import rag
from app.busqueda import Cronometro, registrar_consulta
from app.db import get_db
from app.routes.comun import a_json, chunk_salida, fecha, normalizar, validar_usuario

router = APIRouter(tags=["rag"])


class PreguntaRAG(BaseModel):
    pregunta: str = Field(..., min_length=3)
    k: int = Field(5, ge=1, le=15)
    estrategia: Literal["fixed-size", "sentence-aware", "semantic"] = "sentence-aware"
    idioma: Literal["es", "en"] | None = None
    plataformas: list[str] | None = None
    generos: list[str] | None = None
    tipo: Literal["resumen", "lore", "jugabilidad", "resena", "desarrollo"] | None = None
    fecha_desde: str | None = None
    fecha_hasta: str | None = None
    usuario_id: str | None = None


@router.post("/rag")
def preguntar(p: PreguntaRAG):
    db = get_db()
    p.usuario_id = p.usuario_id.strip() if p.usuario_id else None
    validar_usuario(p.usuario_id)
    filtros = {"idioma": p.idioma, "plataformas": normalizar("plataformas", p.plataformas),
               "generos": normalizar("generos", p.generos),
               "tipo": p.tipo, "fecha_desde": fecha(p.fecha_desde), "fecha_hasta": fecha(p.fecha_hasta, fin_de_dia=True)}
    filtros = {c: v for c, v in filtros.items() if v}
    try:
        with Cronometro() as t:
            chunks, respuesta = rag.responder(db, p.pregunta, k=p.k, estrategia=p.estrategia, **filtros)
    except RuntimeError as e:  # falta configuración (GROQ_API_KEY)
        raise HTTPException(503, str(e))
    except PyMongoError as e:
        raise HTTPException(503, f"Error en la búsqueda en MongoDB: {e}")
    except APIError as e:
        raise HTTPException(502, f"Error al llamar al LLM: {e}")
    cid = registrar_consulta(db, p.pregunta, "rag", chunks, t.ms, p.k, usuario_id=p.usuario_id,
                             estrategia=p.estrategia, filtros=filtros, respuesta_llm=respuesta,
                             modelo_llm=rag.GROQ_MODEL)
    return a_json({"consulta_id": cid, "respuesta": respuesta, "modelo_llm": rag.GROQ_MODEL,
                   "estrategia": p.estrategia, "latencia_ms": round(t.ms, 1),
                   "fuentes": [chunk_salida(c) for c in chunks]})
