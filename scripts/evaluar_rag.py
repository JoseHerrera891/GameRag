"""
Calidad de respuestas por estrategia (parte 1: generación).

Para cada una de las 10 consultas de data/consultas_prueba.json y cada estrategia de
chunking recupera k chunks, genera la respuesta con el LLM (app/rag.py) y la guarda:
  * en la colección `consultas` (tipo_busqueda "rag", con consulta_prueba_id y respuesta_llm)
  * en docs/evidencia/respuestas_rag.json, para calificarlas después

Uso:  python scripts/evaluar_rag.py [--k 5]
"""
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from groq import RateLimitError

from app import busqueda as b
from app import rag
from app.db import get_db

ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
SALIDA = RAIZ / "docs" / "evidencia" / "respuestas_rag.json"


def responder_con_reintentos(db, consulta, k, **filtros):
    for intento in range(5):
        try:
            return rag.responder(db, consulta, k=k, **filtros)
        except RateLimitError:
            espera = 10 * (intento + 1)
            print(f"    límite de Groq, esperando {espera}s")
            time.sleep(espera)
    raise RuntimeError("Groq siguió rechazando las peticiones")


def main():
    k = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 5
    db = get_db()
    consultas = json.loads((RAIZ / "data" / "consultas_prueba.json").read_text(encoding="utf-8"))
    db.consultas.delete_many({"consulta_prueba_id": {"$exists": True}, "tipo_busqueda": "rag"})
    b.buscar_chunks(db, "calentamiento", k=1)  # carga el modelo antes de medir latencias

    resultados = []
    for q in consultas:
        for e in ESTRATEGIAS:
            filtros = {"estrategia": e, "idioma": q["idioma"]}
            with b.Cronometro() as t:
                chunks, respuesta = responder_con_reintentos(db, q["consulta"], k, **filtros)
            cid = b.registrar_consulta(db, q["consulta"], "rag", chunks, t.ms, k, estrategia=e,
                                       filtros={"idioma": q["idioma"]}, respuesta_llm=respuesta,
                                       modelo_llm=rag.GROQ_MODEL, consulta_prueba_id=q["id"])
            resultados.append({
                "consulta_prueba_id": q["id"], "consulta": q["consulta"], "estrategia": e,
                "respuesta": respuesta, "latencia_ms": round(t.ms, 1), "consulta_id": str(cid),
                "fuentes": [{"rank": i, "juego": c["juego"]["titulo"], "tipo": c["tipo"],
                             "score": round(c["score"], 4)} for i, c in enumerate(chunks, 1)],
            })
            print(f"{q['id']} {e:<15} {t.ms:6.0f} ms  {respuesta[:70]!r}")
            time.sleep(1)  # margen para el límite de peticiones de Groq

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps({"modelo_llm": rag.GROQ_MODEL, "k": k, "respuestas": resultados},
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{len(resultados)} respuestas guardadas en {SALIDA.relative_to(RAIZ)} y en `consultas`")


if __name__ == "__main__":
    main()
