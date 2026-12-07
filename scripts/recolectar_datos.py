"""
Recolecta el corpus de GameRAG desde fuentes con licencia libre.

Fuentes
-------
* Wikipedia en español e inglés (texto, licencia CC BY-SA 4.0).
* Wikidata (metadatos estructurados de cada juego, licencia CC0).
* Wikimedia Commons (imágenes con licencia libre; se guarda autor y licencia de cada una).

Salida
------
* data/juegos.json                  -> un registro por juego (metadatos de Wikidata)
* data/documentos/documentos.json   -> secciones de Wikipedia clasificadas por tipo
* data/imagenes.json                -> manifiesto de imágenes con autor y licencia
* data/imagenes/*.jpg|png           -> archivos de imagen (no se suben a git; se regeneran)

Uso:  python scripts/recolectar_datos.py
"""
import html
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
DIR_IMG = DATA / "imagenes"

HEADERS = {"User-Agent": "GameRAG-course-project/1.0 (educational, non-commercial)"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

# Títulos de artículos de Wikipedia en español. Se eligieron para cubrir varios
# géneros (rol, estrategia, plataformas, simulación, exploración espacial) y
# varias plataformas, incluyendo juegos de software libre con capturas propias.
JUEGOS = [
    "Elden Ring", "The Legend of Zelda: Breath of the Wild", "Hollow Knight",
    "Stardew Valley", "Minecraft", "The Witcher 3: Wild Hunt", "Dark Souls",
    "Celeste (videojuego)", "Hades (videojuego)", "Undertale", "Red Dead Redemption 2",
    "God of War (videojuego de 2018)", "Portal 2", "Half-Life 2", "Mass Effect 2",
    "StarCraft II: Wings of Liberty", "Stellaris", "No Man's Sky", "Outer Wilds",
    "Subnautica", "Terraria", "Disco Elysium", "Bloodborne", "Sekiro: Shadows Die Twice",
    "Cuphead", "Doom (videojuego de 2016)", "Persona 5", "Final Fantasy VII",
    "Chrono Trigger", "Metroid Prime", "Super Mario Odyssey", "Civilization VI",
    "Age of Empires II: The Age of Kings", "Baldur's Gate 3", "Cyberpunk 2077",
    "Death Stranding", "Journey (videojuego de 2012)", "Shadow of the Colossus",
    "BioShock", "Ori and the Blind Forest", "Kerbal Space Program",
    "FTL: Faster Than Light", "Homeworld", "EVE Online", "Elite: Dangerous",
    "0 A.D.", "SuperTuxKart", "The Battle for Wesnoth", "OpenTTD", "Freeciv",
    "Warzone 2100", "Xonotic", "Hedgewars", "Luanti", "FreeOrion",
]

# Clasificación de secciones de Wikipedia en tipos de documento del dominio.
TIPOS = {
    "lore": ["argumento", "sinopsis", "trama", "historia", "ambientacion", "escenario",
             "personajes", "universo", "plot", "synopsis", "story", "setting",
             "characters", "premise", "narrative"],
    "jugabilidad": ["jugabilidad", "sistema de juego", "modo de juego", "modos de juego",
                    "mecanica", "caracteristicas", "gameplay", "game mechanics", "multijugador",
                    "multiplayer"],
    "resena": ["recepcion", "critica", "ventas", "legado", "premios", "reception",
               "sales", "legacy", "accolades", "critical"],
    "desarrollo": ["desarrollo", "produccion", "lanzamiento", "musica", "banda sonora",
                   "development", "release", "music", "soundtrack", "production"],
}
EXCLUIR = ["referencias", "notas", "enlaces externos", "vease tambien", "bibliografia",
           "references", "notes", "external links", "see also", "further reading",
           "fuentes", "citas"]

MIN_CHARS = 350
LICENCIA_WIKIPEDIA = "CC BY-SA 4.0"
MAX_IMG_POR_JUEGO = 3
EXT_IMG = (".jpg", ".jpeg", ".png")
# Archivos genéricos que aparecen en muchos artículos y no representan al juego.
IMG_IGNORAR = re.compile(r"(logo|icon|flag|bandera|commons|wiki|symbol|question_book|"
                         r"edit-clear|crystal|nuvola|disambig|portal|star|stub|ambox)", re.I)


def sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", sin_acentos(s)).strip("-")
    return s[:60]


CACHE = RAIZ / ".cache_recoleccion"


def api(url: str, **params):
    """GET a una API de Wikimedia con caché en disco y reintentos respetando Retry-After."""
    import hashlib
    params.update({"format": "json", "formatversion": "2"})
    clave = hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    CACHE.mkdir(exist_ok=True)
    cache = CACHE / f"{clave}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    for intento in range(8):
        r = SESSION.get(url, params=params, timeout=30)
        if r.status_code == 200:
            cache.write_text(r.text, encoding="utf-8")
            time.sleep(1.0)
            return r.json()
        espera = int(r.headers.get("Retry-After", 0)) or 5 * (intento + 1)
        print(f"  ... {r.status_code}, esperando {espera}s")
        time.sleep(espera)
    r.raise_for_status()


def wiki_api(lang: str, **params):
    return api(f"https://{lang}.wikipedia.org/w/api.php", **params)


def limpiar(texto: str) -> str:
    texto = texto.replace("​", "").replace("\xa0", " ")
    texto = re.sub(r"\[\d+\]", "", texto)
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def pagina(lang: str, titulo: str):
    """Texto plano con marcadores de sección, revisión, Wikidata y enlace al otro idioma."""
    d = wiki_api(lang, action="query", titles=titulo, redirects=1,
                 prop="extracts|pageprops|revisions|langlinks|info",
                 explaintext=1, exsectionformat="wiki", ppprop="wikibase_item",
                 rvprop="ids|timestamp", lllang="en", inprop="url")
    p = d["query"]["pages"][0]
    if p.get("missing"):
        return None
    return {
        "titulo": p["title"],
        "texto": p.get("extract", ""),
        "url": p["fullurl"],
        "revision_id": p["revisions"][0]["revid"],
        "revision_fecha": p["revisions"][0]["timestamp"],
        "wikidata": p.get("pageprops", {}).get("wikibase_item"),
        "titulo_en": (p.get("langlinks") or [{}])[0].get("title"),
    }


def clasificar(seccion: str):
    s = sin_acentos(seccion)
    if any(x in s for x in EXCLUIR):
        return None
    for tipo, claves in TIPOS.items():
        if any(c in s for c in claves):
            # "historia del desarrollo" es desarrollo, no lore
            if tipo == "lore" and "desarrollo" in s:
                return "desarrollo"
            return tipo
    return None


def secciones(texto: str):
    """Divide el extracto en (titulo_seccion, cuerpo) por encabezados de nivel 2."""
    partes = re.split(r"^==\s*([^=].*?)\s*==\s*$", texto, flags=re.M)
    yield ("Introducción", partes[0])
    for i in range(1, len(partes) - 1, 2):
        cuerpo = re.sub(r"^=+.*?=+\s*$", "", partes[i + 1], flags=re.M)  # subtítulos
        yield (partes[i], cuerpo)


def documentos_de(pag, lang, juego_slug, titulo_juego):
    docs = []
    for nombre, cuerpo in secciones(pag["texto"]):
        tipo = "resumen" if nombre == "Introducción" else clasificar(nombre)
        cuerpo = limpiar(cuerpo)
        if not tipo or len(cuerpo) < MIN_CHARS:
            continue
        docs.append({
            "juego_slug": juego_slug,
            "titulo": f"{titulo_juego}: {nombre}",
            "tipo": tipo,
            "idioma": lang,
            "seccion_original": nombre,
            "contenido_texto": cuerpo,
            "fuente": {
                "nombre": f"Wikipedia ({lang})",
                "url": pag["url"],
                "licencia": LICENCIA_WIKIPEDIA,
                "revision_id": pag["revision_id"],
                "fecha_revision": pag["revision_fecha"],
            },
        })
    return docs


# --------------------------------------------------------------------- Wikidata
PROPS = {"P178": "desarrolladores", "P123": "distribuidores", "P136": "generos",
         "P400": "plataformas", "P404": "modos_juego", "P57": "directores"}


def wikidata_entidades(ids, props="claims|labels"):
    out = {}
    ids = list(ids)
    for i in range(0, len(ids), 50):
        d = api("https://www.wikidata.org/w/api.php", action="wbgetentities",
                ids="|".join(ids[i:i + 50]), props=props, languages="es|en")
        out.update(d.get("entities", {}))
    return out


def etiqueta(ent):
    labels = ent.get("labels", {})
    return (labels.get("es") or labels.get("en") or {}).get("value")


def fecha_wikidata(claims):
    fechas = []
    for prop in ("P577", "P571"):
        for c in claims.get(prop, []):
            v = c.get("mainsnak", {}).get("datavalue", {}).get("value", {})
            t = v.get("time")
            if t:
                y, m, d = t[1:11].split("-")
                fechas.append(f"{y}-{m if m != '00' else '01'}-{d if d != '00' else '01'}")
        if fechas:
            break
    return min(fechas) + "T00:00:00Z" if fechas else None


# ----------------------------------------------------------------- Imágenes
def info_imagenes(titulos):
    if not titulos:
        return []
    d = api("https://commons.wikimedia.org/w/api.php", action="query",
            titles="|".join(titulos[:50]), prop="imageinfo",
            iiprop="url|size|extmetadata|mime", iiurlwidth=512)
    res = []
    for p in d.get("query", {}).get("pages", []):
        ii = (p.get("imageinfo") or [None])[0]
        if not ii or ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if ii.get("width", 0) < 300:
            continue
        meta = ii.get("extmetadata", {})
        val = lambda k: re.sub(r"<[^>]+>", "", html.unescape(meta.get(k, {}).get("value", ""))).strip()
        res.append({
            "archivo_commons": p["title"],
            "url_origen": ii["descriptionurl"],
            "url_descarga": ii.get("thumburl") or ii["url"],
            "descripcion": val("ImageDescription")[:500] or p["title"][5:].rsplit(".", 1)[0],
            "autor": val("Artist")[:200] or "Desconocido",
            "licencia": val("LicenseShortName") or "Ver página de Commons",
            "ancho": ii.get("width"), "alto": ii.get("height"),
        })
    return res


def imagenes_de(pag_es, titulo_juego):
    """Imágenes usadas en el artículo en español (es.wikipedia no admite uso legítimo,
    así que todas están en Commons con licencia libre). Respaldo: búsqueda en Commons."""
    d = wiki_api("es", action="query", titles=pag_es["titulo"], prop="images", imlimit=50)
    titulos = [i["title"] for i in d["query"]["pages"][0].get("images", [])
               if i["title"].lower().endswith(EXT_IMG) and not IMG_IGNORAR.search(i["title"])]
    titulos = [t.replace("Archivo:", "File:") for t in titulos]
    candidatas = info_imagenes(titulos)
    if len(candidatas) < 2:
        q = re.sub(r"\s*\(.*?\)", "", titulo_juego)
        s = api("https://commons.wikimedia.org/w/api.php", action="query", list="search",
                srsearch=f'"{q}" filetype:bitmap', srnamespace=6, srlimit=10)
        extra = [r["title"] for r in s.get("query", {}).get("search", [])
                 if not IMG_IGNORAR.search(r["title"])]
        vistos = {c["archivo_commons"] for c in candidatas}
        candidatas += [c for c in info_imagenes(extra) if c["archivo_commons"] not in vistos]
    return candidatas[:MAX_IMG_POR_JUEGO]


def descargar(url, destino: Path):
    if destino.exists() and destino.stat().st_size > 0:
        return True
    for intento in range(6):
        r = SESSION.get(url, timeout=60)
        if r.status_code == 200:
            destino.write_bytes(r.content)
            return True
        espera = int(r.headers.get("Retry-After", 0)) or 5 * (intento + 1)
        if espera > 60:
            print(f"  ! servidor pide esperar {espera}s, se omite {destino.name}")
            return False
        time.sleep(espera)
    print(f"  ! no se pudo descargar {url} ({r.status_code})")
    return False


# --------------------------------------------------------------------- main
def main():
    DIR_IMG.mkdir(parents=True, exist_ok=True)
    (DATA / "documentos").mkdir(parents=True, exist_ok=True)

    paginas = {}
    for titulo in JUEGOS:
        es = pagina("es", titulo)
        if not es or not es["wikidata"]:
            print(f"! sin artículo o sin Wikidata: {titulo}")
            continue
        en = pagina("en", es["titulo_en"]) if es["titulo_en"] else None
        paginas[titulo] = (es, en)
        print(f"ok  {es['titulo']}  (en: {en['titulo'] if en else '-'})")
        time.sleep(0.2)

    # Metadatos de Wikidata y etiquetas de las entidades referenciadas
    ents = wikidata_entidades({es["wikidata"] for es, _ in paginas.values()}, "claims|labels")
    refs = set()
    for e in ents.values():
        for prop in PROPS:
            for c in e.get("claims", {}).get(prop, []):
                v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
                if isinstance(v, dict) and "id" in v:
                    refs.add(v["id"])
    etiquetas = {k: etiqueta(v) for k, v in wikidata_entidades(refs, "labels").items()}

    juegos, documentos, imagenes = [], [], []
    for titulo, (es, en) in paginas.items():
        ent = ents[es["wikidata"]]
        claims = ent.get("claims", {})
        fecha = fecha_wikidata(claims)
        if not fecha:
            print(f"! sin fecha de lanzamiento en Wikidata, se omite: {titulo}")
            continue
        nombre = etiqueta(ent) or re.sub(r"\s*\(.*?\)", "", es["titulo"])
        slug = slugify(nombre)
        juego = {
            "slug": slug,
            "titulo": nombre,
            "fecha_lanzamiento": fecha,
            "wikidata_id": es["wikidata"],
            "fuentes": {"wikipedia_es": es["url"], "wikipedia_en": en["url"] if en else None,
                        "wikidata": f"https://www.wikidata.org/wiki/{es['wikidata']}"},
        }
        for prop, campo in PROPS.items():
            vals = []
            for c in claims.get(prop, []):
                v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
                lab = etiquetas.get(v["id"]) if isinstance(v, dict) and "id" in v else None
                if lab and lab not in vals:
                    vals.append(lab)
            juego[campo] = vals
        juegos.append(juego)

        documentos += documentos_de(es, "es", slug, nombre)
        if en:
            documentos += documentos_de(en, "en", slug, nombre)

        for n, img in enumerate(imagenes_de(es, nombre), 1):
            ext = ".png" if img["url_descarga"].lower().split("?")[0].endswith(".png") else ".jpg"
            archivo = f"{slug}_{n}{ext}"
            if descargar(img["url_descarga"], DIR_IMG / archivo):
                img.update({"juego_slug": slug, "ruta_archivo": f"data/imagenes/{archivo}"})
                imagenes.append(img)
            time.sleep(1.0)
        print(f"   {nombre}: {sum(d['juego_slug'] == slug for d in documentos)} docs, "
              f"{sum(i['juego_slug'] == slug for i in imagenes)} imágenes")

    guardar = lambda ruta, datos: ruta.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    guardar(DATA / "juegos.json", juegos)
    guardar(DATA / "documentos" / "documentos.json", documentos)
    guardar(DATA / "imagenes.json", imagenes)
    print(f"\nTotal: {len(juegos)} juegos, {len(documentos)} documentos, {len(imagenes)} imágenes")


if __name__ == "__main__":
    sys.exit(main())
