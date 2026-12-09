"""Utilidades compartidas por las rutas."""
from datetime import datetime
from functools import lru_cache

from bson import ObjectId
from fastapi import HTTPException

from app.db import get_db


def a_json(valor):
    """Convierte ObjectId y fechas para que la respuesta sea JSON."""
    if isinstance(valor, ObjectId):
        return str(valor)
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {k: a_json(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [a_json(v) for v in valor]
    return valor


def validar_usuario(usuario_id):
    """Devuelve el usuario o lanza 400/404; None si no se envió usuario."""
    if not usuario_id:
        return None
    if not ObjectId.is_valid(usuario_id):
        raise HTTPException(400, "usuario_id no es un ObjectId válido")
    usuario = get_db().usuarios.find_one({"_id": ObjectId(usuario_id)}, {"historial_consultas": 0})
    if not usuario:
        raise HTTPException(404, "Usuario no encontrado")
    return usuario


def lista(texto):
    """'PC, Linux' -> ['PC', 'Linux']"""
    return [t.strip() for t in texto.split(",") if t.strip()] if texto else None


@lru_cache
def _valores(campo):
    """Valores reales de un campo de `juegos`, indexados en minúscula."""
    return {v.lower(): v for v in get_db().juegos.distinct(campo) if isinstance(v, str)}


def normalizar(campo, valores):
    """Quita espacios y corrige mayúsculas: 'linux ' -> 'Linux'. Los desconocidos se dejan igual."""
    if not valores:
        return None
    reales = _valores(campo)
    limpios = [v.strip() for v in valores if v and v.strip()]
    return [reales.get(v.lower(), v) for v in limpios] or None


def fecha(texto, fin_de_dia=False):
    """'2020-12-31' -> datetime. Con fin_de_dia (para fecha_hasta) incluye todo ese día."""
    texto = (texto or "").strip()
    if not texto:
        return None
    try:
        valor = datetime.fromisoformat(texto)
    except ValueError:
        raise HTTPException(400, f"Fecha inválida: {texto} (usar AAAA-MM-DD)")
    if fin_de_dia and len(texto) == 10:
        valor = valor.replace(hour=23, minute=59, second=59, microsecond=999000)
    return valor


def chunk_salida(c):
    return {"chunk_id": str(c["_id"]), "doc_id": str(c["doc_id"]), "juego": c["juego"]["titulo"],
            "tipo": c["tipo"], "idioma": c["idioma"], "estrategia": c["estrategia_chunking"],
            "chunk_index": c["chunk_index"], "score": round(c["score"], 4), "texto": c["chunk_texto"]}
