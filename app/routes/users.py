"""Usuarios e historial de consultas (RF-06)."""
from fastapi import APIRouter

from app.db import get_db
from app.routes.comun import a_json, validar_usuario

router = APIRouter(prefix="/users", tags=["usuarios"])


@router.get("")
def listar_usuarios():
    usuarios = get_db().usuarios.find({}, {"nombre": 1, "correo": 1})
    return a_json(list(usuarios))


@router.get("/{usuario_id}/history")
def historial(usuario_id: str):
    usuario = validar_usuario(usuario_id)
    doc = get_db().usuarios.find_one({"_id": usuario["_id"]}, {"historial_consultas": 1})
    historial = sorted(doc.get("historial_consultas", []), key=lambda h: h["fecha"], reverse=True)
    return a_json({"usuario_id": usuario["_id"], "nombre": usuario.get("nombre"),
                   "total": len(historial), "historial": historial})
