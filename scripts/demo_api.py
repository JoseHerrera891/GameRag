"""
Evidencia de la demo: llama a la API en ejecución y guarda peticiones y respuestas reales
en docs/evidencia/demo_api.md.

Cada sección va entre marcadores y se puede regenerar sola, sin tocar las demás:
  busqueda     búsqueda semántica y filtros híbridos (vector + plataforma + género + fecha)
  imagenes     texto -> imagen, imagen -> imagen y multimodal (imagen + texto) con CLIP
  rag          RAG complejo: preguntas que combinan varios juegos y filtros
  estrategias  una misma consulta con fixed-size, sentence-aware y semantic
  historial    historial del usuario después de la demo

Requiere la API corriendo:  uvicorn app.main:app
Uso:  python scripts/demo_api.py [seccion ...]      (sin argumentos: todas)
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
API = "http://localhost:8000"
SALIDA = RAIZ / "docs" / "evidencia" / "demo_api.md"
CONSULTAS_IMG = RAIZ / "docs" / "evidencia" / "consultas_imagen"

GENEROS_ESTRATEGIA = ["estrategia en tiempo real", "videojuego de estrategia",
                      "videojuego de estrategia por turnos", "4X"]


def usuario_demo():
    return requests.get(f"{API}/users").json()[0]


def peticion(metodo, ruta, datos):
    cuerpo = json.dumps(datos, ensure_ascii=False, indent=2)
    return f"```http\n{metodo} {ruta}\n{cuerpo}\n```\n"


def tabla_chunks(resultados, largo=110):
    filas = ["| # | Juego | Tipo | Idioma | Score | Fragmento |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(resultados, 1):
        texto = re.sub(r"\s+", " ", r["texto"])[:largo].replace("|", "/")
        filas.append(f"| {i} | {r['juego']} | {r['tipo']} | {r['idioma']} | {r['score']:.3f} | {texto}… |")
    return "\n".join(filas) + "\n"


def buscar(datos):
    r = requests.post(f"{API}/search", data=datos)
    r.raise_for_status()
    return r.json()


def preguntar(datos):
    r = requests.post(f"{API}/rag", json=datos)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- secciones

def seccion_busqueda(u):
    s = ["## Búsqueda semántica y filtros híbridos (`POST /search`)\n",
         "La consulta se convierte en un vector de 384 dimensiones y `$vectorSearch` devuelve los chunks "
         "más similares. Los filtros se aplican dentro del índice vectorial (campos `filter`), antes de "
         "calcular la similitud, no después.\n",
         "### 1. Búsqueda semántica sin filtros\n",
         "La consulta no nombra el juego: se encuentra por significado.\n"]
    datos = {"consulta": "juego de supervivencia explorando un océano en un planeta alienígena", "k": 5,
             "usuario_id": u["_id"]}
    r = buscar(datos)
    s += [peticion("POST", "/search", datos), f"Latencia: {r['latencia_ms']} ms\n", tabla_chunks(r["resultados"])]

    consulta = "construir y gestionar una civilización a lo largo de la historia"
    s += ["### 2. La misma consulta sin filtros y con filtros híbridos\n",
          "Sin filtros:\n"]
    datos = {"consulta": consulta, "k": 5, "usuario_id": u["_id"]}
    r = buscar(datos)
    s += [peticion("POST", "/search", datos), f"Latencia: {r['latencia_ms']} ms\n", tabla_chunks(r["resultados"])]

    s.append("Con filtros: solo juegos de estrategia, disponibles en Linux y lanzados desde 2010.\n")
    datos = {"consulta": consulta, "k": 5, "plataformas": "Linux", "generos": ",".join(GENEROS_ESTRATEGIA),
             "fecha_desde": "2010-01-01", "usuario_id": u["_id"]}
    r = buscar(datos)
    s += [peticion("POST", "/search", datos), f"Latencia: {r['latencia_ms']} ms\n", tabla_chunks(r["resultados"]),
          "Los filtros dejan fuera juegos anteriores a 2010 (Freeciv, The Battle for Wesnoth, Warzone 2100) "
          "y los que no son de estrategia o no están en Linux.\n"]

    s += ["### 3. Búsqueda de texto completo (`modo=texto`)\n",
          "Usa el índice `$text` sobre `documentos`: busca la palabra, no el significado.\n"]
    datos = {"consulta": "dragones", "modo": "texto", "k": 5}
    r = buscar(datos)
    filas = ["| # | Juego | Documento | Tipo | Idioma | Score |", "|---|---|---|---|---|---|"]
    filas += [f"| {i} | {x['juego']} | {x['titulo']} | {x['tipo']} | {x['idioma']} | {x['score']:.3f} |"
              for i, x in enumerate(r["resultados"], 1)]
    s += [peticion("POST", "/search", datos), f"Latencia: {r['latencia_ms']} ms\n", "\n".join(filas) + "\n"]
    return "\n".join(s)


def buscar_imagen(datos, archivo=None):
    files = None
    if archivo:
        files = {"imagen": (archivo, (CONSULTAS_IMG / archivo).read_bytes())}
    r = requests.post(f"{API}/search", data={"modo": "imagen", **datos}, files=files)
    r.raise_for_status()
    return r.json()


def miniatura(ruta, alto=70):
    return f'<img src="{ruta}" height="{alto}">'


def tabla_imagenes(resultados):
    filas = ["| # | Imagen | Juego | Score |", "|---|---|---|---|"]
    filas += [f"| {i} | {miniatura('../../' + r['ruta_archivo'], 50)} | {r['juego']} | {r['score']:.3f} |"
              for i, r in enumerate(resultados, 1)]
    return "\n".join(filas) + "\n"


def marcar(juego, esperado):
    return f"**{juego}**" if juego == esperado else juego


def top(resultados, esperado):
    return ", ".join(marcar(x["juego"], esperado) for x in resultados)


def seccion_imagenes(u):
    s = ["## Búsqueda de imágenes con CLIP (`POST /search`, `modo=imagen`)\n",
         "La colección `imagenes` tiene una portada o logo por juego (52), con su embedding CLIP de 512 "
         "dimensiones en el índice `vector_index_img`. CLIP pone textos e imágenes en el mismo espacio, "
         "así que la consulta puede ser un texto, una imagen o las dos. Las imágenes de consulta no están "
         "en la colección: son capturas y artes de Wikimedia Commons con licencia libre "
         "(ver [consultas_imagen/fuentes.md](consultas_imagen/fuentes.md)).\n",
         "### 1. Texto → imagen\n",
         "Se describe lo que se quiere ver, sin nombrar el juego.\n"]
    for consulta in ["underwater ocean diving", "red cowboy western", "a penguin driving a kart"]:
        datos = {"consulta": consulta, "k": 3, "usuario_id": u["_id"]}
        r = buscar_imagen(datos)
        s += [peticion("POST", "/search", {"modo": "imagen", **datos}),
              f"Latencia: {r['latencia_ms']} ms\n", tabla_imagenes(r["resultados"])]

    s += ["### 2. Imagen → imagen\n",
          "Se sube una imagen y se buscan las más parecidas. La consulta nunca es idéntica a la imagen "
          "guardada: es otro logo, otra portada o una captura del juego.\n",
          "| Imagen de consulta | Qué es | Top-1 | Score | Top-2 | Top-3 | ¿Acierta? |",
          "|---|---|---|---|---|---|---|"]
    casos = [("xonotic_2.png", "Icono antiguo de Xonotic", "Xonotic"),
             ("kerbal-space-program_3.png", "Portada del disco de la banda sonora de Kerbal Space Program",
              "Kerbal Space Program"),
             ("luanti_2.jpg", "Captura de Luanti (Minetest)", "Luanti"),
             ("warzone-2100_1.jpg", "Pantalla principal de Warzone 2100", "Warzone 2100"),
             ("supertuxkart_1.png", "Captura de una carrera en SuperTuxKart", "SuperTuxKart")]
    for archivo, que, esperado in casos:
        r = buscar_imagen({"k": 3, "usuario_id": u["_id"]}, archivo)["resultados"]
        acierto = "sí" if r[0]["juego"] == esperado else "no"
        s.append(f"| {miniatura('consultas_imagen/' + archivo)} | {que} | {marcar(r[0]['juego'], esperado)} | "
                 f"{r[0]['score']:.3f} | {marcar(r[1]['juego'], esperado)} | {marcar(r[2]['juego'], esperado)} "
                 f"| {acierto} |")
    s += ["",
          "En negrita el juego correcto. Los cuatro primeros encuentran su juego en el primer lugar. La captura de SuperTuxKart no: la base solo tiene el logo "
          "del juego, que no se parece a una carrera, y CLIP la acerca a la portada colorida de Super Mario "
          "Odyssey. Con una sola imagen por juego, una captura de gameplay solo acierta si se parece a la "
          "portada o al logo guardado.\n",
          "### 3. Multimodal: imagen sola frente a imagen + texto\n",
          "Con imagen y texto, la API suma los dos vectores CLIP normalizados y busca con el resultado. El "
          "texto corrige los casos en que la imagen sola falla.\n",
          "| Imagen de consulta | Texto agregado | Solo imagen (top-3) | Imagen + texto (top-3) |",
          "|---|---|---|---|"]
    multimodal = [("celeste_2.png", "pixel art mountain climbing platformer", "Celeste"),
                  ("supertuxkart_1.png", "open source kart racing game with Tux the penguin", "SuperTuxKart"),
                  ("0-a-d_1.jpg", "ancient civilizations real-time strategy", "0 A.D.")]

    for archivo, texto, esperado in multimodal:
        sola = buscar_imagen({"k": 3, "usuario_id": u["_id"]}, archivo)["resultados"]
        mixta = buscar_imagen({"consulta": texto, "k": 3, "usuario_id": u["_id"]}, archivo)["resultados"]
        s.append(f"| {miniatura('consultas_imagen/' + archivo)} | {texto} | {top(sola, esperado)} | "
                 f"{top(mixta, esperado)} |")
    s += ["",
          "En negrita el juego correcto. Con la portada de Celeste, la imagen sola pone primero a Stellaris "
          "(otra portada con montañas y cielo) y el texto sube Celeste al primer lugar. En SuperTuxKart y "
          "0 A.D. el juego correcto no estaba en el top-3 y con el texto entra al segundo lugar.\n",
          "Ejemplo de la petición multimodal (`multipart/form-data`):\n",
          "```bash\ncurl -X POST localhost:8000/search -F modo=imagen -F k=3 \\\n"
          "  -F \"imagen=@docs/evidencia/consultas_imagen/celeste_2.png\" \\\n"
          "  -F \"consulta=pixel art mountain climbing platformer\"\n```\n"]
    return "\n".join(s)


def seccion_rag(u):
    s = ["## RAG complejo (`POST /rag`)\n",
         "La API recupera los k chunks más similares (con los filtros indicados), los numera como contexto "
         "y el LLM responde citando cada afirmación con `[n]`, donde n es la posición en `fuentes`.\n"]
    casos = [
        ("Pregunta que combina varios juegos y filtros de plataforma, género y fecha",
         {"pregunta": "¿Qué juegos de estrategia para Linux lanzados desde 2010 hay y en qué se diferencian "
                      "sus mecánicas?", "k": 8, "plataformas": ["Linux"], "generos": GENEROS_ESTRATEGIA,
          "fecha_desde": "2010-01-01", "usuario_id": u["_id"]}),
        ("Comparación entre dos juegos",
         {"pregunta": "Compara cómo se explora el mundo en Outer Wilds y en Subnautica", "k": 8,
          "usuario_id": u["_id"]},
         "**Limitación observada.** La pregunta se convierte en un solo vector, y ese vector quedó más cerca "
         "de los chunks de uno de los dos juegos, así que el otro no entró en el top-k. El modelo no inventó "
         "la parte que faltaba: dijo que el contexto no alcanzaba. Para preguntas comparativas habría que "
         "dividir la pregunta en una búsqueda por juego y unir los resultados antes de generar."),
        ("Pregunta en inglés con filtro de tipo de documento (reseñas)",
         {"pregunta": "How did critics receive Hollow Knight and what did they praise?", "k": 5,
          "idioma": "en", "tipo": "resena", "usuario_id": u["_id"]}),
    ]
    for i, (titulo, datos, *nota) in enumerate(casos, 1):
        r = preguntar(datos)
        s += [f"### {i}. {titulo}\n", peticion("POST", "/rag", datos),
              f"Modelo: `{r['modelo_llm']}` · estrategia: `{r['estrategia']}` · latencia: {r['latencia_ms']} ms\n",
              "**Respuesta:**\n", "> " + r["respuesta"].strip().replace("\n", "\n> ") + "\n",
              "**Fuentes recuperadas:**\n", tabla_chunks(r["fuentes"], largo=90)]
        s += [n + "\n" for n in nota]
    return "\n".join(s)


def seccion_estrategias(u):
    q = next(c for c in json.loads((RAIZ / "data" / "consultas_prueba.json").read_text(encoding="utf-8"))
             if c["id"] == "Q08")
    s = ["## La misma consulta con las tres estrategias de chunking\n",
         f"Consulta de prueba **{q['id']}**: *{q['consulta']}* (juego esperado: Kerbal Space Program). "
         "Se ejecuta igual con cada estrategia; solo cambia `estrategia`, es decir, qué colección de chunks "
         "se consulta. Arriba los 3 primeros fragmentos recuperados, abajo la respuesta del RAG.\n"]
    resumen = ["| Estrategia | Juego top-1 | Score top-1 | ¿Kerbal en el top-5? | ¿El RAG responde? |",
               "|---|---|---|---|---|"]
    for e in ["fixed-size", "sentence-aware", "semantic"]:
        busqueda = buscar({"consulta": q["consulta"], "k": 5, "estrategia": e, "idioma": q["idioma"],
                           "usuario_id": u["_id"]})["resultados"]
        rag = preguntar({"pregunta": q["consulta"], "k": 5, "estrategia": e, "idioma": q["idioma"],
                         "usuario_id": u["_id"]})
        s += [f"### {e}\n", tabla_chunks(busqueda[:3], largo=220),
              "**Respuesta del RAG:**\n", "> " + rag["respuesta"].strip().replace("\n", "\n> ") + "\n"]
        kerbal = any("Kerbal" in r["juego"] for r in busqueda)
        responde = "Kerbal" in rag["respuesta"]
        resumen.append(f"| {e} | {busqueda[0]['juego']} | {busqueda[0]['score']:.3f} | "
                       f"{'sí' if kerbal else 'no'} | {'sí' if responde else 'no'} |")
    s += ["### Resumen\n", "\n".join(resumen) + "\n",
          "El pasaje sobre diseñar cohetes existe en las tres colecciones y en todas abre el chunk. La "
          "diferencia es lo que viene después: en fixed-size el chunk se llena hasta 256 tokens y sigue con "
          "otros temas del artículo, mientras que en sentence-aware mide menos de la mitad y trata solo del "
          "diseño de naves. Como el embedding representa todo el chunk, el de fixed-size queda \"diluido\" y "
          "otros juegos espaciales lo superan; el chunk más enfocado sube al primer lugar (score 0.853) y el "
          "modelo puede responder.\n"]
    return "\n".join(s)


def seccion_historial(u):
    r = requests.get(f"{API}/users/{u['_id']}/history").json()
    filas = ["| Fecha (UTC) | Tipo | Estrategia | Consulta |", "|---|---|---|---|"]
    filas += [f"| {h['fecha'][:19].replace('T', ' ')} | {h['tipo_busqueda']} | {h.get('estrategia_usada') or '-'} "
              f"| {h['consulta'][:80]} |" for h in r["historial"][:10]]
    return "\n".join([
        "## Historial del usuario (`GET /users/{id}/history`)\n",
        f"Cada búsqueda con `usuario_id` se agrega al historial de **{r['nombre']}** con `$push` + `$slice: -20` "
        f"(se guardan las últimas 20). Total actual: {r['total']}. Últimas 10:\n",
        peticion("GET", f"/users/{u['_id']}/history", {}).replace("{}\n", ""), "\n".join(filas) + "\n"])


SECCIONES = {"busqueda": seccion_busqueda, "imagenes": seccion_imagenes, "rag": seccion_rag, "estrategias": seccion_estrategias,
             "historial": seccion_historial}
ORDEN = ["busqueda", "imagenes", "rag", "estrategias", "historial"]


def main():
    pedidas = sys.argv[1:] or list(SECCIONES)
    try:
        requests.get(f"{API}/health", timeout=5).raise_for_status()
    except requests.RequestException:
        sys.exit("La API no responde. Inicia primero: uvicorn app.main:app")

    previas = {}
    if SALIDA.exists():
        for nombre, cuerpo in re.findall(r"<!-- seccion:(\w+) -->\n(.*?)\n<!-- /seccion -->",
                                          SALIDA.read_text(encoding="utf-8"), re.S):
            previas[nombre] = cuerpo
    u = usuario_demo()
    for nombre in pedidas:
        print(f"generando {nombre}...")
        previas[nombre] = SECCIONES[nombre](u)

    partes = ["# Demo de la API de GameRAG\n",
              f"Salida real de `scripts/demo_api.py` contra la API local y MongoDB Atlas "
              f"(última ejecución: {datetime.now():%Y-%m-%d %H:%M}). Los fragmentos se recortan para leerlos.\n"]
    partes += [f"<!-- seccion:{n} -->\n{previas[n]}\n<!-- /seccion -->\n" for n in ORDEN if n in previas]
    SALIDA.write_text("\n".join(partes), encoding="utf-8")
    print(f"guardado en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
