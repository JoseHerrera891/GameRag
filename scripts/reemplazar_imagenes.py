"""Reemplaza las imágenes del dataset por una carpeta revisada a mano.

Uso:
  python scripts/reemplazar_imagenes.py <carpeta> [--db]

* Asocia cada archivo de <carpeta> con un juego de data/juegos.json por su nombre.
* Copia las imágenes a data/imagenes/<slug>_1.<ext> y borra las anteriores.
* Reescribe data/imagenes.json (mismo formato que usa ingest.py).
* Con --db reemplaza la colección `imagenes` (embeddings CLIP) y actualiza
  `documentos.imagenes` sin tocar juegos, documentos ni chunks.
"""
import difflib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
DATA = RAIZ / "data"
DIR_IMG = DATA / "imagenes"
EXT = {".png", ".jpg", ".jpeg", ".webp"}

# Juegos cuya imagen es la portada; el resto son logos.
PORTADAS = {
    "final-fantasy-vii", "god-of-war", "hades", "half-life-2", "homeworld", "mass-effect-2",
    "metroid-prime", "no-man-s-sky", "ori-and-the-blind-forest", "outer-wilds", "persona-5",
    "portal-2", "red-dead-redemption-2", "sekiro-shadows-die-twice", "shadow-of-the-colossus",
    "starcraft-ii-wings-of-liberty", "stardew-valley", "stellaris", "subnautica",
    "super-mario-odyssey", "terraria", "the-legend-of-zelda-breath-of-the-wild",
    "the-witcher-3-wild-hunt", "warzone-2100",
}
LICENCIA = "Uso legítimo (portada o logo tomado de Wikipedia), con fines académicos"


def clave(texto):
    texto = texto.lower().replace("iii", "3").replace("lengend", "legend")
    return re.sub(r"[^a-z0-9]+", "-", texto).strip("-")


def asociar(archivos, juegos):
    claves = {clave(j["slug"]): j["slug"] for j in juegos}
    claves.update({clave(j["titulo"]): j["slug"] for j in juegos})
    pares = {}
    for f in archivos:
        k = re.sub(r"-logo$", "", clave(f.stem))
        k = re.sub(r"-2016$", "", k)
        match = difflib.get_close_matches(k, claves, n=1, cutoff=0.6)
        if not match:
            sys.exit(f"Sin juego para {f.name}")
        slug = claves[match[0]]
        if slug in pares:
            sys.exit(f"{f.name} y {pares[slug].name} apuntan a {slug}")
        pares[slug] = f
    faltan = {j["slug"] for j in juegos} - set(pares)
    if faltan:
        sys.exit(f"Faltan imágenes de: {sorted(faltan)}")
    return pares


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    origen = Path(sys.argv[1])
    juegos = {j["slug"]: j for j in json.loads((DATA / "juegos.json").read_text(encoding="utf-8"))}
    archivos = [f for f in origen.iterdir() if f.suffix.lower() in EXT]
    pares = asociar(archivos, list(juegos.values()))

    from PIL import Image

    for viejo in DIR_IMG.iterdir():
        if viejo.suffix.lower() in EXT:
            viejo.unlink()
    manifiesto = []
    for slug, f in sorted(pares.items()):
        destino = DIR_IMG / f"{slug}_1{f.suffix.lower()}"
        shutil.copyfile(f, destino)
        ancho, alto = Image.open(destino).size
        j = juegos[slug]
        clase = "portada" if slug in PORTADAS else "logo"
        manifiesto.append({
            "archivo_commons": f.name,
            "url_origen": j["fuentes"].get("wikipedia_en") or j["fuentes"]["wikipedia_es"],
            "descripcion": f"{clase.capitalize()} de {j['titulo']}",
            "autor": ", ".join(j.get("distribuidores") or j.get("desarrolladores") or ["Desconocido"]),
            "licencia": LICENCIA, "ancho": ancho, "alto": alto,
            "juego_slug": slug, "ruta_archivo": f"data/imagenes/{destino.name}",
            "clase": clase,
        })
        print(f"{f.name:45} -> {destino.name}")
    (DATA / "imagenes.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    print(f"\n{len(manifiesto)} imágenes en data/imagenes y data/imagenes.json")

    if "--db" in sys.argv:
        cargar_db(manifiesto)


def cargar_db(manifiesto):
    from bson import ObjectId
    from PIL import Image
    from sentence_transformers import SentenceTransformer

    from app.db import CLIP_MODEL, get_db

    db = get_db()
    ids_juego = {j["slug"]: j for j in db.juegos.find({}, {"slug": 1, "generos": 1})}
    clip = SentenceTransformer(CLIP_MODEL)
    pil = [Image.open(RAIZ / m["ruta_archivo"]).convert("RGB") for m in manifiesto]
    embs = clip.encode(pil, batch_size=16, normalize_embeddings=True, show_progress_bar=True)
    ahora = datetime.now(timezone.utc)
    filas = []
    for m, emb in zip(manifiesto, embs):
        juego = ids_juego[m["juego_slug"]]
        filas.append({
            "_id": ObjectId(), "juego_id": juego["_id"],
            "ruta_archivo": m["ruta_archivo"], "url_origen": m["url_origen"],
            "descripcion": m["descripcion"],
            "etiquetas": [g.lower() for g in juego["generos"]] + [m["clase"]],
            "autor": m["autor"], "licencia": m["licencia"],
            "ancho": int(m["ancho"]), "alto": int(m["alto"]),
            "embedding": emb.tolist(), "modelo": CLIP_MODEL, "fecha_ingesta": ahora,
        })
    borradas = db.imagenes.delete_many({}).deleted_count
    db.imagenes.insert_many(filas)
    for f in filas:
        db.documentos.update_many({"juego_id": f["juego_id"]}, {"$set": {"imagenes": [f["_id"]]}})
    print(f"imagenes: {borradas} borradas, {len(filas)} insertadas; documentos.imagenes actualizado")


if __name__ == "__main__":
    main()
