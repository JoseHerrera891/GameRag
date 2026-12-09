"""POST /search: búsqueda vectorial, de texto completo, por imagen y multimodal."""
import io
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image

from app.busqueda import Cronometro, buscar_chunks, buscar_imagenes, buscar_texto, registrar_consulta
from app.db import get_db
from app.routes.comun import a_json, chunk_salida, fecha, lista, normalizar, validar_usuario

router = APIRouter(tags=["búsqueda"])


@router.post("/search")
def search(  # sin async: FastAPI la ejecuta en un hilo aparte y no bloquea otras peticiones
    consulta: str | None = Form(None, description="Texto de la consulta"),
    modo: Literal["vectorial", "texto", "imagen"] = Form("vectorial"),
    imagen: UploadFile | None = File(None, description="Imagen para buscar imágenes similares"),
    k: int = Form(5, ge=1, le=20),
    estrategia: Literal["fixed-size", "sentence-aware", "semantic"] = Form("sentence-aware"),
    idioma: Literal["es", "en"] | None = Form(None),
    plataformas: str | None = Form(None, description="Separadas por coma, ej: PC,Linux"),
    generos: str | None = Form(None, description="Separados por coma"),
    tipo: Literal["resumen", "lore", "jugabilidad", "resena", "desarrollo"] | None = Form(None),
    fecha_desde: str | None = Form(None, description="AAAA-MM-DD"),
    fecha_hasta: str | None = Form(None, description="AAAA-MM-DD"),
    usuario_id: str | None = Form(None),
):
    db = get_db()
    consulta = consulta.strip() if consulta else None
    usuario_id = usuario_id.strip() if usuario_id else None
    validar_usuario(usuario_id)
    pil = None
    if imagen is not None and imagen.filename:
        try:
            pil = Image.open(io.BytesIO(imagen.file.read())).convert("RGB")
        except Exception:
            raise HTTPException(400, "El archivo enviado no es una imagen válida")
        modo = "imagen"
    if not consulta and pil is None:
        raise HTTPException(400, "Envía una consulta de texto o una imagen")

    if modo == "imagen":
        with Cronometro() as t:
            res = buscar_imagenes(db, texto=consulta, imagen=pil, k=k)
        entrada = "texto+imagen" if consulta and pil else ("imagen" if pil else "texto")
        filtros = {"entrada": entrada}
        salida = [{"imagen_id": str(r["_id"]), "juego": r["juego"]["titulo"],
                   "ruta_archivo": r["ruta_archivo"], "url_origen": r["url_origen"],
                   "autor": r.get("autor"), "licencia": r.get("licencia"),
                   "score": round(r["score"], 4)} for r in res]
        texto_registro = consulta or f"[imagen] {imagen.filename}"
        cid = registrar_consulta(db, texto_registro, "imagen", res, t.ms, k,
                                 usuario_id=usuario_id, filtros=filtros)
    elif modo == "texto":
        with Cronometro() as t:
            res = buscar_texto(db, consulta, k=k, idioma=idioma)
        filtros = {"idioma": idioma} if idioma else {}
        salida = [{"doc_id": str(r["_id"]), "juego": r["juego_titulo"], "titulo": r["titulo"],
                   "tipo": r["tipo"], "idioma": r["idioma"], "score": round(r["score"], 4)} for r in res]
        cid = registrar_consulta(db, consulta, "texto", res, t.ms, k,
                                 usuario_id=usuario_id, filtros=filtros)
    else:
        filtros = {"idioma": idioma, "plataformas": normalizar("plataformas", lista(plataformas)),
                   "generos": normalizar("generos", lista(generos)),
                   "tipo": tipo, "fecha_desde": fecha(fecha_desde), "fecha_hasta": fecha(fecha_hasta, fin_de_dia=True)}
        filtros = {c: v for c, v in filtros.items() if v}
        with Cronometro() as t:
            res = buscar_chunks(db, consulta, k=k, estrategia=estrategia, **filtros)
        salida = [chunk_salida(c) for c in res]
        cid = registrar_consulta(db, consulta, "vectorial", res, t.ms, k, usuario_id=usuario_id,
                                 estrategia=estrategia, filtros=filtros)

    return a_json({"consulta_id": cid, "modo": modo, "latencia_ms": round(t.ms, 1),
                   "total": len(salida), "resultados": salida})
