"""
Calidad de respuestas por estrategia (parte 2: calificación).

Lee docs/evidencia/respuestas_rag.json (generado por evaluar_rag.py) y califica cada respuesta:

  Automático
    * cobertura   fracción de `juegos_relevantes` que la respuesta nombra
    * abstencion  1 si la respuesta dice que el contexto no alcanza

    * idioma_ok   responde en el idioma de la consulta (conteo de palabras frecuentes es/en)

  Juez LLM (modelo distinto al que responde, para no calificarse a sí mismo), notas de 1 a 5
    * correcta    coincide con la `respuesta_esperada`
    * fiel        solo afirma lo que está en los chunks recuperados (no inventa)
    * completa    responde todo lo que pide la pregunta

Guarda las notas en docs/evidencia/calificaciones_rag.json y en `metricas` del documento
de `consultas` correspondiente.

Uso:  python scripts/calificar_rag.py
"""
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from bson import ObjectId
from groq import RateLimitError

from app.db import get_db
from app.rag import cliente_groq

JUEZ = "qwen/qwen3.8-27b"
ENTRADA = RAIZ / "docs" / "evidencia" / "respuestas_rag.json"
SALIDA = RAIZ / "docs" / "evidencia" / "calificaciones_rag.json"

PALABRAS = {"es": {"el", "la", "los", "las", "es", "un", "una", "del", "que", "juego", "con", "por"},
            "en": {"the", "is", "an", "of", "and", "game", "with", "which", "by", "it"}}

ABSTENCION = re.compile(r"no (contiene|incluye|menciona|proporciona|hay)|no (se )?encuentra|"
                        r"does not (contain|include|mention)|no information", re.I)

INSTRUCCIONES = """Eres un evaluador estricto de un sistema RAG sobre videojuegos.
Califica la RESPUESTA con enteros de 1 a 5:
- correcta: qué tanto coincide con la RESPUESTA ESPERADA (5 = mismos hechos y juegos; 1 = incorrecta o no responde).
- fiel: qué tanto se apoya SOLO en el CONTEXTO (5 = todo está en el contexto; 1 = inventa datos).
  Si la respuesta dice que el contexto no alcanza y es cierto, fiel = 5.
- completa: qué tanto cubre todo lo que pide la PREGUNTA (5 = todo; 1 = nada).
Devuelve solo JSON: {"correcta": n, "fiel": n, "completa": n, "comentario": "una frase"}"""


def normalizar(texto):
    texto = re.sub(r"['’]", "", texto)  # Baldur's / Baldur’s
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def cobertura(respuesta, titulos):
    r = f" {normalizar(respuesta)} "
    return sum(f" {normalizar(t)} " in r for t in titulos) / len(titulos)


def idioma_de(texto):
    """'es', 'en' o None si la respuesta es tan corta que no se puede saber (ej. 'Hollow Knight [1]')."""
    palabras = normalizar(texto).split()
    conteo = {i: sum(p in PALABRAS[i] for p in palabras) for i in PALABRAS}
    if conteo["es"] == conteo["en"]:
        return None
    return max(conteo, key=conteo.get)


def textos_de_chunks(db, consulta_id):
    registro = db.consultas.find_one({"_id": ObjectId(consulta_id)}, {"resultados": 1})
    ids = [r["chunk_id"] for r in registro["resultados"]]
    por_id = {c["_id"]: c["chunk_texto"] for c in db.chunks.find({"_id": {"$in": ids}}, {"chunk_texto": 1})}
    return [por_id[i] for i in ids if i in por_id]


def juzgar(pregunta, esperada, contexto, respuesta):
    contenido = (f"PREGUNTA: {pregunta}\n\nRESPUESTA ESPERADA: {esperada}\n\n"
                 "CONTEXTO:\n" + "\n\n".join(f"[{i}] {t}" for i, t in enumerate(contexto, 1)) +
                 f"\n\nRESPUESTA: {respuesta}")
    for intento in range(5):
        try:
            r = cliente_groq().chat.completions.create(
                model=JUEZ, temperature=0, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": INSTRUCCIONES},
                          {"role": "user", "content": contenido}])
            nota = json.loads(r.choices[0].message.content)
            return {"correcta": int(nota["correcta"]), "fiel": int(nota["fiel"]),
                    "completa": int(nota["completa"]), "comentario": str(nota.get("comentario", ""))}
        except RateLimitError:
            time.sleep(10 * (intento + 1))
        except (json.JSONDecodeError, KeyError, ValueError):
            time.sleep(1)  # salida mal formada: se vuelve a pedir
    raise RuntimeError("El juez no devolvió una calificación válida")


def main():
    db = get_db()
    datos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    pruebas = {q["id"]: q for q in json.loads((RAIZ / "data" / "consultas_prueba.json").read_text(encoding="utf-8"))}
    titulos = {j["slug"]: j["titulo"] for j in json.loads((RAIZ / "data" / "juegos.json").read_text(encoding="utf-8"))}

    calificaciones = []
    for r in datos["respuestas"]:
        q = pruebas[r["consulta_prueba_id"]]
        nota = juzgar(q["consulta"], q["respuesta_esperada"], textos_de_chunks(db, r["consulta_id"]),
                      r["respuesta"])
        nota["abstencion"] = int(bool(ABSTENCION.search(r["respuesta"])))
        # si se abstiene, nombrar el juego de la pregunta no cuenta como acierto
        nota["cobertura"] = 0.0 if nota["abstencion"] else round(
            cobertura(r["respuesta"], [titulos[s] for s in q["juegos_relevantes"]]), 2)
        nota["idioma_ok"] = idioma_de(r["respuesta"]) in (None, q["idioma"])
        db.consultas.update_one({"_id": ObjectId(r["consulta_id"])},
                                {"$set": {"metricas": {**nota, "juez": JUEZ}}})
        calificaciones.append({"consulta_prueba_id": r["consulta_prueba_id"], "estrategia": r["estrategia"],
                               "latencia_ms": r["latencia_ms"], **nota})
        print(f"{r['consulta_prueba_id']} {r['estrategia']:<15} cob={nota['cobertura']:.2f} "
              f"C={nota['correcta']} F={nota['fiel']} K={nota['completa']} "
              f"idioma={'ok' if nota['idioma_ok'] else 'NO'}  {nota['comentario'][:60]}")
        time.sleep(1)

    SALIDA.write_text(json.dumps({"juez": JUEZ, "modelo_llm": datos["modelo_llm"],
                                  "calificaciones": calificaciones}, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(f"\n{len(calificaciones)} calificaciones guardadas en {SALIDA.relative_to(RAIZ)} y en `consultas`")


if __name__ == "__main__":
    main()
