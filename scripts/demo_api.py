"""
Evidencia de la demo: llama a la API en ejecución y guarda peticiones y respuestas reales
en docs/evidencia/demo_api.md.

Cada sección va entre marcadores y se puede regenerar sola, sin tocar las demás:
  busqueda     búsqueda semántica y filtros híbridos (vector + plataforma + género + fecha)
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


SECCIONES = {"busqueda": seccion_busqueda, "rag": seccion_rag, "estrategias": seccion_estrategias,
             "historial": seccion_historial}
ORDEN = ["busqueda", "imagenes", "rag", "estrategias", "historial"]  # imagenes: pendiente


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
