"""
Agrega a docs/evidencia/experimento_chunking.md el análisis de los chunks generados:
cantidad, longitud promedio (tokens y caracteres) y chunks por documento, por estrategia.

Se calcula con una agregación ($group) sobre la colección `chunks`. La sección va entre
marcadores, antes de la conclusión, y se puede regenerar sin tocar el resto del archivo.

Uso:  python scripts/analisis_chunks.py
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.db import get_db

REPORTE = RAIZ / "docs" / "evidencia" / "experimento_chunking.md"
INICIO, FIN = "<!-- chunks -->", "<!-- /chunks -->"
ANCLA = "## Conclusión"

PIPELINE = [
    {"$group": {
        "_id": "$estrategia_chunking",
        "chunks": {"$sum": 1},
        "documentos": {"$addToSet": "$doc_id"},
        "tokens": {"$avg": "$num_tokens"},
        "tokens_min": {"$min": "$num_tokens"},
        "tokens_max": {"$max": "$num_tokens"},
        "caracteres": {"$avg": {"$strLenCP": "$chunk_texto"}},
    }},
    {"$project": {"chunks": 1, "tokens": 1, "tokens_min": 1, "tokens_max": 1, "caracteres": 1,
                  "por_documento": {"$divide": ["$chunks", {"$size": "$documentos"}]}}},
    {"$sort": {"_id": 1}},
]


def seccion(filas, largos):
    t = {f["_id"]: f for f in filas}
    fs, sa, se = t["fixed-size"], t["sentence-aware"], t["semantic"]
    filas = [fs, sa, se]
    tabla = ["| Estrategia | Chunks | Chunks por documento | Tokens promedio | Tokens mín – máx "
             "| Caracteres promedio |", "|---|---|---|---|---|---|"]
    tabla += [f"| {f['_id']} | {f['chunks']} | {f['por_documento']:.1f} | {f['tokens']:.0f} | "
              f"{f['tokens_min']} – {f['tokens_max']} | {f['caracteres']:.0f} |" for f in filas]
    return "\n".join([
        INICIO,
        "## Chunks generados por estrategia\n",
        "Calculado con un `$group` sobre la colección `chunks` (`scripts/analisis_chunks.py`). "
        "Los tokens son del tokenizador del modelo de embeddings.\n",
        "\n".join(tabla) + "\n",
        f"- **fixed-size** produce los chunks más largos ({fs['tokens']:.0f} tokens en promedio): llena "
        f"cada ventana hasta 256 tokens sin mirar dónde termina una idea, así que cada chunk mezcla más "
        f"temas. Es la causa de la dilución de su embedding que se ve en Q02, Q04 y Q08.",
        f"- **sentence-aware** genera más chunks ({sa['chunks']}, {sa['por_documento']:.1f} por documento) "
        f"y más cortos ({sa['tokens']:.0f} tokens): el límite de 5 oraciones corta antes de llegar a 256 "
        f"tokens y la oración de solapamiento repite contenido entre chunks vecinos.",
        f"- **semantic** queda en medio en cantidad ({se['chunks']}) pero tiene los chunks más cortos en "
        f"promedio ({se['tokens']:.0f} tokens) y la mayor variación (desde {se['tokens_min']} tokens): "
        f"corta donde cambia el tema, sin importar cuántas oraciones lleve.",
        "",
        "Chunks más cortos y enfocados recuperan mejor el pasaje exacto, a cambio de más documentos "
        "en la colección: sentence-aware tiene un "
        f"{(sa['chunks'] / fs['chunks'] - 1) * 100:.0f} % más de chunks que fixed-size.\n",
        f"**Chunks de más de 256 tokens.** En sentence-aware ({largos['sentence-aware']}) y semantic "
        f"({largos['semantic']}) son oraciones sueltas más largas que el límite, como una lista de "
        "personajes de Final Fantasy VII en una sola oración. Estas estrategias nunca cortan dentro de "
        "una oración, así que la oración queda entera en su chunk y el modelo solo lee sus primeros 256 "
        "tokens al vectorizarla. En fixed-size el máximo pasa de 256 a 258 porque el texto del chunk se "
        "reconstruye y se vuelve a tokenizar, lo que puede cambiar uno o dos tokens en los bordes.",
        FIN,
    ])


def main():
    db = get_db()
    filas = list(db.chunks.aggregate(PIPELINE))
    largos = {e: db.chunks.count_documents({"estrategia_chunking": e, "num_tokens": {"$gt": 258}})
              for e in ["sentence-aware", "semantic"]}
    texto = REPORTE.read_text(encoding="utf-8")
    nueva = seccion(filas, largos)
    if INICIO in texto:
        antes, resto = texto.split(INICIO, 1)
        texto = antes + nueva + resto.split(FIN, 1)[1]
    else:
        if texto.count(ANCLA) != 1:
            sys.exit(f"No se encontró '{ANCLA}' en {REPORTE.name}")
        texto = texto.replace(ANCLA, nueva + "\n\n" + ANCLA)
    REPORTE.write_text(texto, encoding="utf-8")
    for f in filas:
        print(f"{f['_id']:15} {f['chunks']:5} chunks  {f['tokens']:.0f} tokens  {f['caracteres']:.0f} car.")
    print(f"guardado en {REPORTE.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
