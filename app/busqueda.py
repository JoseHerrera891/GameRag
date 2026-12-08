"""Consultas de GameRAG sobre MongoDB (las usan la API, la verificación y el experimento)."""
import time
from datetime import datetime, timezone
from functools import lru_cache

import numpy as np
from bson import ObjectId

from app.db import CLIP_MODEL, EMBEDDING_MODEL

MAX_HISTORIAL = 20


@lru_cache
def modelo_texto():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(EMBEDDING_MODEL)
    m.max_seq_length = 258
    return m


@lru_cache
def modelo_clip():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(CLIP_MODEL)


def filtro_vectorial(estrategia=None, idioma=None, plataformas=None, generos=None,
                     tipo=None, fecha_desde=None, fecha_hasta=None):
    """Construye el filtro de $vectorSearch con los campos declarados como 'filter'."""
    f = []
    if estrategia:
        f.append({"estrategia_chunking": estrategia})
    if idioma:
        f.append({"idioma": idioma})
    if plataformas:
        f.append({"plataformas": {"$in": plataformas}})
    if generos:
        f.append({"generos": {"$in": generos}})
    if tipo:
        f.append({"tipo": tipo})
    if fecha_desde:
        f.append({"fecha": {"$gte": fecha_desde}})
    if fecha_hasta:
        f.append({"fecha": {"$lte": fecha_hasta}})
    return {"$and": f} if len(f) > 1 else (f[0] if f else None)


def buscar_chunks(db, consulta, k=5, num_candidates=None, **filtros):
    """RF-01/RF-02: top-k chunks por similitud coseno con filtros previos."""
    vector = modelo_texto().encode(consulta, normalize_embeddings=True).tolist()
    etapa = {"index": "vector_index", "path": "embedding", "queryVector": vector,
             "numCandidates": num_candidates or max(100, k * 20), "limit": k}
    filtro = filtro_vectorial(**filtros)
    if filtro:
        etapa["filter"] = filtro
    return list(db.chunks.aggregate([
        {"$vectorSearch": etapa},
        {"$project": {"embedding": 0, "parametros_chunking": 0,
                      "score": {"$meta": "vectorSearchScore"}}},
        {"$lookup": {"from": "juegos", "localField": "juego_id", "foreignField": "_id",
                     "as": "juego", "pipeline": [{"$project": {"titulo": 1, "slug": 1}}]}},
        {"$unwind": "$juego"},
    ]))


def buscar_texto(db, consulta, k=5, idioma=None):
    """RF-03: búsqueda de texto completo con el índice idx_texto."""
    filtro = {"$text": {"$search": consulta}}
    if idioma:
        filtro["idioma"] = idioma
    return list(db.documentos.find(
        filtro, {"titulo": 1, "juego_titulo": 1, "tipo": 1, "idioma": 1,
                 "score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).limit(k))


def buscar_imagenes(db, texto=None, imagen=None, k=5):
    """RF-04: imágenes similares a un texto, a una imagen (PIL) o a ambos (multimodal) con CLIP."""
    clip = modelo_clip()
    if texto and imagen is not None:
        v = clip.encode(texto, normalize_embeddings=True) + clip.encode(imagen, normalize_embeddings=True)
        vector = (v / np.linalg.norm(v)).tolist()
    else:
        entrada = imagen if imagen is not None else texto
        vector = clip.encode(entrada, normalize_embeddings=True).tolist()
    return list(db.imagenes.aggregate([
        {"$vectorSearch": {"index": "vector_index_img", "path": "embedding",
                           "queryVector": vector, "numCandidates": max(50, k * 10), "limit": k}},
        {"$project": {"embedding": 0, "score": {"$meta": "vectorSearchScore"}}},
        {"$lookup": {"from": "juegos", "localField": "juego_id", "foreignField": "_id",
                     "as": "juego", "pipeline": [{"$project": {"titulo": 1}}]}},
        {"$unwind": "$juego"},
    ]))


def documento_completo(db, doc_id):
    """Patrón 2: documento con su juego e imágenes referenciadas en una sola agregación."""
    return next(db.documentos.aggregate([
        {"$match": {"_id": ObjectId(doc_id)}},
        {"$lookup": {"from": "juegos", "localField": "juego_id", "foreignField": "_id", "as": "juego"}},
        {"$unwind": "$juego"},
        {"$lookup": {"from": "imagenes", "localField": "imagenes", "foreignField": "_id",
                     "as": "imagenes", "pipeline": [{"$project": {"embedding": 0}}]}},
    ]), None)


def registrar_consulta(db, consulta, tipo_busqueda, resultados, latencia_ms, k,
                       usuario_id=None, estrategia=None, filtros=None, respuesta_llm=None,
                       modelo_llm=None, consulta_prueba_id=None, metricas=None):
    """Guarda la consulta en `consultas` y la agrega al historial acotado del usuario (RF-06)."""
    ahora = datetime.now(timezone.utc)
    registro = {
        "usuario_id": ObjectId(usuario_id) if usuario_id else None,
        "consulta": consulta, "tipo_busqueda": tipo_busqueda,
        "estrategia_chunking": estrategia, "filtros": filtros or {}, "k": int(k),
        "resultados": [
            {"rank": i, "score": float(r["score"]),
             **({"chunk_id": r["_id"], "doc_id": r["doc_id"]} if "doc_id" in r else
                {"imagen_id": r["_id"]} if tipo_busqueda == "imagen" else {"doc_id": r["_id"]}),
             **({"juego_id": r["juego_id"]} if "juego_id" in r else {})}
            for i, r in enumerate(resultados, 1)
        ],
        "latencia_ms": float(latencia_ms), "fecha": ahora,
    }
    for campo, valor in (("respuesta_llm", respuesta_llm), ("modelo_llm", modelo_llm),
                         ("consulta_prueba_id", consulta_prueba_id), ("metricas", metricas)):
        if valor is not None:
            registro[campo] = valor
    consulta_id = db.consultas.insert_one(registro).inserted_id
    if usuario_id:
        db.usuarios.update_one({"_id": ObjectId(usuario_id)}, {"$push": {"historial_consultas": {
            "$each": [{"consulta_id": consulta_id, "fecha": ahora, "consulta": consulta,
                       "tipo_busqueda": tipo_busqueda, "estrategia_usada": estrategia}],
            "$slice": -MAX_HISTORIAL}}})
    return consulta_id


class Cronometro:
    def __enter__(self):
        self.inicio = time.perf_counter()
        return self

    def __exit__(self, *a):
        self.ms = (time.perf_counter() - self.inicio) * 1000
