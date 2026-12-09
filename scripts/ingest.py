"""
Ingesta del corpus de GameRAG en MongoDB.

Lee data/juegos.json, data/documentos/documentos.json y data/imagenes.json
(generados por scripts/recolectar_datos.py) y carga:

  juegos      -> un documento por juego
  imagenes    -> embedding CLIP (512) de cada imagen, referenciando su juego
  documentos  -> secciones de texto, referenciando juego e imágenes
  chunks      -> cada documento dividido con las 3 estrategias y vectorizado (384),
                 con los campos de filtro (idioma, tipo, plataformas, géneros, fecha)
                 copiados en cada chunk
  usuarios    -> usuarios semilla con historial vacío

Uso:
    python scripts/ingest.py            # falla si ya hay datos
    python scripts/ingest.py --reset    # vacía las colecciones y vuelve a cargar
"""
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from bson import ObjectId
from PIL import Image
from sentence_transformers import SentenceTransformer

from app import chunking
from app.db import CLIP_MODEL, EMBEDDING_MODEL, get_db

DATA = RAIZ / "data"
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
COLECCIONES = ["juegos", "documentos", "chunks", "imagenes", "usuarios", "consultas"]

USUARIOS_SEMILLA = [
    {"nombre": "Usuario Demo", "correo": "demo@gamerag.example",
     "preferencias": {"idioma": "es", "plataformas": ["Microsoft Windows"]}},
    {"nombre": "Analista de Pruebas", "correo": "analista@gamerag.example",
     "preferencias": {"idioma": "es", "plataformas": []}},
    {"nombre": "English Tester", "correo": "tester@gamerag.example",
     "preferencias": {"idioma": "en", "plataformas": ["PlayStation 4"]}},
]

PALABRAS_CAPTURA = re.compile(r"(screenshot|captura|gameplay|screen|ingame|in-game)", re.I)


def fecha(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def cargar_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8"))


def metadatos_documento(doc, juego):
    """Metadatos que cambian según el tipo de documento (esquema flexible)."""
    texto = doc["contenido_texto"]
    meta = {"seccion_original": doc["seccion_original"],
            "num_palabras": len(texto.split()),
            "num_caracteres": len(texto)}
    if doc["tipo"] == "resena":
        puntajes = {}
        for sitio in ("Metacritic", "OpenCritic", "GameRankings"):
            m = re.search(sitio + r"[^.\d]{0,80}?(\d{2,3})(?:\s*(?:/|de|sobre|out of)\s*100)", texto)
            if m:
                puntajes[sitio] = int(m.group(1))
        if puntajes:
            meta["puntuaciones"] = puntajes
    elif doc["tipo"] == "jugabilidad":
        meta["modos_juego"] = juego.get("modos_juego", [])
    elif doc["tipo"] == "desarrollo":
        meta["desarrolladores"] = juego.get("desarrolladores", [])
        meta["directores"] = juego.get("directores", [])
    elif doc["tipo"] == "lore":
        meta["generos"] = juego.get("generos", [])
    return meta


def main():
    db = get_db()
    if "--reset" in sys.argv:
        for c in COLECCIONES:
            db[c].delete_many({})
        print("Colecciones vaciadas (--reset)")
    elif db.juegos.estimated_document_count() or db.chunks.estimated_document_count():
        sys.exit("La base ya tiene datos. Use --reset para recargar.")

    juegos = cargar_json(DATA / "juegos.json")
    documentos = cargar_json(DATA / "documentos" / "documentos.json")
    imagenes = cargar_json(DATA / "imagenes.json")
    ahora = datetime.now(timezone.utc)

    # ------------------------------------------------------------------ juegos
    ids_juego, info_juego = {}, {}
    for j in juegos:
        doc = {**j, "fecha_lanzamiento": fecha(j["fecha_lanzamiento"])}
        ids_juego[j["slug"]] = db.juegos.insert_one(doc).inserted_id
        info_juego[j["slug"]] = doc
    print(f"juegos: {len(ids_juego)}")

    # ---------------------------------------------------------------- imágenes
    t0 = time.time()
    clip = SentenceTransformer(CLIP_MODEL)
    validas = [i for i in imagenes if (RAIZ / i["ruta_archivo"]).exists() and i["juego_slug"] in ids_juego]
    pil = [Image.open(RAIZ / i["ruta_archivo"]).convert("RGB") for i in validas]
    emb_img = clip.encode(pil, batch_size=16, normalize_embeddings=True, show_progress_bar=True)
    imgs_por_juego = {}
    filas = []
    for img, emb in zip(validas, emb_img):
        juego = info_juego[img["juego_slug"]]
        etiquetas = [g.lower() for g in juego["generos"]]
        if PALABRAS_CAPTURA.search(img["archivo_commons"] + " " + img["descripcion"]):
            etiquetas.append("captura de pantalla")
        if img.get("clase"):
            etiquetas.append(img["clase"])
        _id = ObjectId()
        imgs_por_juego.setdefault(img["juego_slug"], []).append(_id)
        filas.append({
            "_id": _id, "juego_id": ids_juego[img["juego_slug"]],
            "ruta_archivo": img["ruta_archivo"], "url_origen": img["url_origen"],
            "descripcion": img["descripcion"], "etiquetas": etiquetas,
            "autor": img["autor"], "licencia": img["licencia"],
            "ancho": int(img["ancho"]), "alto": int(img["alto"]),
            "embedding": emb.tolist(), "modelo": CLIP_MODEL, "fecha_ingesta": ahora,
        })
    if filas:
        db.imagenes.insert_many(filas)
    del clip
    print(f"imagenes: {len(filas)} ({time.time() - t0:.0f}s)")

    # ------------------------------------------------- documentos y chunks
    modelo = SentenceTransformer(EMBEDDING_MODEL)
    # El modelo viene con max_seq_length=128; su arquitectura (XLM-R) admite 512
    # posiciones, así que se amplía para que lea los chunks completos de 256 tokens.
    modelo.max_seq_length = chunking.CHUNK_TOKENS + 2
    totales = {e: 0 for e in ESTRATEGIAS}
    t0 = time.time()
    for n, d in enumerate(documentos, 1):
        if d["juego_slug"] not in ids_juego:
            continue
        juego = info_juego[d["juego_slug"]]
        fuente = dict(d["fuente"])
        fuente["fecha_revision"] = fecha(fuente["fecha_revision"])
        doc = {
            "juego_id": ids_juego[d["juego_slug"]], "juego_titulo": juego["titulo"],
            "titulo": d["titulo"], "tipo": d["tipo"], "idioma": d["idioma"],
            "fecha": juego["fecha_lanzamiento"], "contenido_texto": d["contenido_texto"],
            "fuente": fuente, "imagenes": imgs_por_juego.get(d["juego_slug"], []),
            "metadatos": metadatos_documento(d, juego), "fecha_ingesta": ahora,
        }
        doc_id = db.documentos.insert_one(doc).inserted_id

        filas = []
        for estrategia in ESTRATEGIAS:
            textos = chunking.dividir(d["contenido_texto"], estrategia, d["idioma"], modelo)
            embs = modelo.encode(textos, batch_size=32, normalize_embeddings=True)
            for i, (texto, emb) in enumerate(zip(textos, embs)):
                filas.append({
                    "doc_id": doc_id, "juego_id": doc["juego_id"], "chunk_index": i,
                    "estrategia_chunking": estrategia,
                    "parametros_chunking": chunking.PARAMETROS[estrategia],
                    "chunk_texto": texto,
                    "num_tokens": chunking.contar_tokens(modelo.tokenizer, texto),
                    "embedding": emb.tolist(), "modelo": EMBEDDING_MODEL,
                    "idioma": doc["idioma"], "tipo": doc["tipo"],
                    "plataformas": juego["plataformas"], "generos": juego["generos"],
                    "fecha": doc["fecha"], "fecha_ingesta": ahora,
                })
            totales[estrategia] += len(textos)
        db.chunks.insert_many(filas)
        if n % 25 == 0:
            print(f"  {n}/{len(documentos)} documentos ({time.time() - t0:.0f}s)")
    print(f"documentos: {db.documentos.count_documents({})}")
    print(f"chunks: {totales}")

    # ---------------------------------------------------------------- usuarios
    for u in USUARIOS_SEMILLA:
        db.usuarios.insert_one({**u, "fecha_registro": ahora, "historial_consultas": []})
    print(f"usuarios: {len(USUARIOS_SEMILLA)}")
    print(f"\nIngesta completa en {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
