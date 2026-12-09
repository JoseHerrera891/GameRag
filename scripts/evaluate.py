"""
Experimento de chunking: ejecuta las 10 consultas de data/consultas_prueba.json con
cada estrategia, registra cada ejecución en la colección `consultas` (chunks
recuperados con score y rank) y calcula métricas de recuperación.

Métricas (un resultado es relevante si su juego está en `juegos_relevantes`):
  * hit@k        1 si algún resultado del top-k es relevante
  * MRR          1 / posición del primer resultado relevante
  * precision@k  fracción de resultados relevantes en el top-k

Uso:  python scripts/evaluate.py [--k 5]
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app import busqueda as b
from app.db import get_db

ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]


def main():
    k = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 5
    db = get_db()
    consultas = json.loads((RAIZ / "data" / "consultas_prueba.json").read_text(encoding="utf-8"))
    slugs = {j["_id"]: j["slug"] for j in db.juegos.find({}, {"slug": 1})}
    # repetir el experimento (las respuestas RAG de evaluar_rag.py no se tocan)
    db.consultas.delete_many({"consulta_prueba_id": {"$exists": True}, "tipo_busqueda": "vectorial"})
    b.buscar_chunks(db, "calentamiento", k=1)  # carga el modelo antes de medir latencias

    filas, resumen = [], {e: {"hit": 0, "mrr": 0, "p": 0, "ms": 0} for e in ESTRATEGIAS}
    for q in consultas:
        relevantes = set(q["juegos_relevantes"])
        for e in ESTRATEGIAS:
            with b.Cronometro() as t:
                res = b.buscar_chunks(db, q["consulta"], k=k, estrategia=e, idioma=q["idioma"])
            rel = [slugs.get(r["juego_id"]) in relevantes for r in res]
            primero = next((i for i, x in enumerate(rel, 1) if x), None)
            m = {"hit_at_k": float(any(rel)), "mrr": 1 / primero if primero else 0.0,
                 "precision_at_k": sum(rel) / k}
            b.registrar_consulta(db, q["consulta"], "vectorial", res, t.ms, k, estrategia=e,
                                 filtros={"idioma": q["idioma"]}, consulta_prueba_id=q["id"],
                                 metricas=m)
            r = resumen[e]
            r["hit"] += m["hit_at_k"]; r["mrr"] += m["mrr"]; r["p"] += m["precision_at_k"]; r["ms"] += t.ms
            top = res[0]["juego"]["titulo"] if res else "-"
            filas.append(f"| {q['id']} | {e} | {m['hit_at_k']:.0f} | {m['mrr']:.2f} | "
                         f"{m['precision_at_k']:.2f} | {top} | {res[0]['score']:.3f} |" if res else
                         f"| {q['id']} | {e} | 0 | 0 | 0 | - | - |")

    n = len(consultas)
    salida = [f"# Experimento de chunking (k = {k}, {n} consultas)\n",
              "## Resumen por estrategia\n",
              "| Estrategia | Hit@k | MRR | Precision@k | Latencia media (ms) | Chunks |",
              "|---|---|---|---|---|---|"]
    for e, r in resumen.items():
        total = db.chunks.count_documents({"estrategia_chunking": e})
        salida.append(f"| {e} | {r['hit'] / n:.2f} | {r['mrr'] / n:.2f} | {r['p'] / n:.2f} | "
                      f"{r['ms'] / n:.0f} | {total} |")
    salida += ["\n## Detalle por consulta\n",
               "| Consulta | Estrategia | Hit | RR | P@k | Juego top-1 | Score top-1 |",
               "|---|---|---|---|---|---|---|"] + filas
    texto = "\n".join(salida)
    print(texto)
    destino = RAIZ / "docs" / "evidencia" / "experimento_chunking.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    # conserva lo que viene después: calidad de respuestas (tabla_calidad.py) y conclusión
    previo = destino.read_text(encoding="utf-8") if destino.exists() else ""
    if "<!-- calidad -->" in previo:
        texto += "\n\n<!-- calidad -->" + previo.split("<!-- calidad -->", 1)[1].rstrip("\n")
    destino.write_text(texto + "\n", encoding="utf-8")
    print(f"\nResultados guardados en {destino.relative_to(RAIZ)} y en la colección consultas")


if __name__ == "__main__":
    main()
