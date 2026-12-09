"""
Agrega a docs/evidencia/experimento_chunking.md la sección de calidad de las respuestas:
una tabla que junta las métricas de recuperación (evaluate.py, colección `consultas`) con
las de calidad (calificar_rag.py), y el detalle por consulta.

La sección va entre marcadores, así que se puede regenerar sin tocar el resto del archivo.

Uso:  python scripts/tabla_calidad.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.db import get_db

ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
EVIDENCIA = RAIZ / "docs" / "evidencia"
REPORTE = EVIDENCIA / "experimento_chunking.md"
INICIO, FIN = "<!-- calidad -->", "<!-- /calidad -->"


def promedio(filas, campo):
    return sum(f[campo] for f in filas) / len(filas)


def recuperacion(db):
    """Promedios de hit@k y MRR guardados por evaluate.py."""
    res = {}
    for e in ESTRATEGIAS:
        m = [c["metricas"] for c in db.consultas.find(
            {"consulta_prueba_id": {"$exists": True}, "tipo_busqueda": "vectorial",
             "estrategia_chunking": e}, {"metricas": 1})]
        res[e] = {"hit": promedio(m, "hit_at_k"), "mrr": promedio(m, "mrr")} if m else None
    return res


def main():
    datos = json.loads((EVIDENCIA / "calificaciones_rag.json").read_text(encoding="utf-8"))
    notas = datos["calificaciones"]
    rec = recuperacion(get_db())

    s = [INICIO, "## Calidad de las respuestas del RAG\n",
         f"Cada consulta se respondió con `{datos['modelo_llm']}` usando los 5 chunks recuperados con cada "
         f"estrategia (`scripts/evaluar_rag.py`) y se calificó con `scripts/calificar_rag.py`: cobertura y "
         f"abstenciones se calculan automáticamente; correcta, fiel y completa (de 1 a 5) las pone un juez "
         f"distinto al modelo que responde (`{datos['juez']}`), comparando con la `respuesta_esperada`.\n",
         "| Estrategia | Hit@5 | MRR | Cobertura (0-1) | Correcta (1-5) | Fiel (1-5) | Completa (1-5) "
         "| Sin información | Idioma correcto | Latencia RAG (ms) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for e in ESTRATEGIAS:
        f = [n for n in notas if n["estrategia"] == e]
        r = rec[e]
        s.append(f"| {e} | {r['hit']:.2f} | {r['mrr']:.2f} | " if r else f"| {e} | - | - | ")
        s[-1] += (f"{promedio(f, 'cobertura'):.2f} | {promedio(f, 'correcta'):.1f} | "
                  f"{promedio(f, 'fiel'):.1f} | {promedio(f, 'completa'):.1f} | "
                  f"{sum(n['abstencion'] for n in f)}/{len(f)} | {sum(n['idioma_ok'] for n in f)}/{len(f)} | "
                  f"{promedio(f, 'latencia_ms'):.0f} |")
    s += ["\nLa latencia RAG incluye la búsqueda y la generación en Groq; la de recuperación sola está "
          "en el resumen de arriba.\n",
          "### Detalle por consulta\n",
          "| Consulta | Estrategia | Cobertura | Correcta | Fiel | Completa | Sin info | Idioma | Comentario del juez |",
          "|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(notas, key=lambda n: (n["consulta_prueba_id"], ESTRATEGIAS.index(n["estrategia"]))):
        comentario = n["comentario"].replace("|", "/").replace("\n", " ")
        s.append(f"| {n['consulta_prueba_id']} | {n['estrategia']} | {n['cobertura']:.2f} | {n['correcta']} | "
                 f"{n['fiel']} | {n['completa']} | {'sí' if n['abstencion'] else 'no'} | "
                 f"{'ok' if n['idioma_ok'] else 'NO'} | {comentario} |")
    s.append(FIN)
    seccion = "\n".join(s)

    texto = REPORTE.read_text(encoding="utf-8")
    if INICIO in texto:
        antes, resto = texto.split(INICIO, 1)
        texto = antes + seccion + resto.split(FIN, 1)[1]
    else:
        texto = texto.rstrip("\n") + "\n\n" + seccion + "\n"
    REPORTE.write_text(texto, encoding="utf-8")
    print(seccion.split("### Detalle")[0])


if __name__ == "__main__":
    main()
