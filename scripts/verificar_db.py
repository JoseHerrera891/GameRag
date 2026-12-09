"""
Verificación y evidencia de la base de datos de GameRAG.

Comprueba la conexión, el contenido de cada colección, los índices (estándar y
vectoriales), que los validadores rechazan documentos inválidos, y ejecuta una
consulta de ejemplo por cada patrón de acceso. Escribe el reporte en
docs/evidencia/verificacion.md además de imprimirlo.

Uso:  python scripts/verificar_db.py
"""
import io
import sys
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from bson import ObjectId
from pymongo.errors import WriteError

from app import busqueda as b
from app.db import get_client, get_db


def titulo(t):
    print(f"\n## {t}\n")


def tabla(filas, columnas):
    print("| " + " | ".join(columnas) + " |")
    print("|" + "---|" * len(columnas))
    for f in filas:
        print("| " + " | ".join(str(x).replace("|", "/") for x in f) + " |")


def corto(s, n=90):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n - 1] + "…"


def verificar(db):
    info = get_client().server_info()
    host = get_client().address
    print(f"# Verificación de la base de datos GameRAG\n")
    print(f"- Fecha: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}")
    print(f"- Servidor: MongoDB {info['version']} (Atlas, host `{host[0].split('.')[0]}…`)")
    print(f"- Base de datos: `{db.name}`")

    # ------------------------------------------------------------------ colecciones
    titulo("1. Colecciones, documentos e índices")
    filas = []
    for c in ["juegos", "documentos", "chunks", "imagenes", "usuarios", "consultas"]:
        opts = db[c].options()
        idx = [i["name"] for i in db[c].list_indexes()]
        vec = [f"{i['name']} ({i.get('status')})" for i in db[c].list_search_indexes()]
        filas.append([c, db[c].count_documents({}), "sí" if "validator" in opts else "no",
                      ", ".join(idx), ", ".join(vec) or "-"])
    tabla(filas, ["Colección", "Documentos", "$jsonSchema", "Índices", "Índices vectoriales"])

    titulo("2. Volumen del corpus")
    filas = [[r["_id"]["estrategia"], r["_id"]["idioma"], r["n"], round(r["tokens"], 1)]
             for r in db.chunks.aggregate([
                 {"$group": {"_id": {"estrategia": "$estrategia_chunking", "idioma": "$idioma"},
                             "n": {"$sum": 1}, "tokens": {"$avg": "$num_tokens"}}},
                 {"$sort": {"_id.estrategia": 1, "_id.idioma": 1}}])]
    tabla(filas, ["Estrategia", "Idioma", "Chunks", "Tokens promedio"])
    print()
    filas = [[r["_id"]["tipo"], r["_id"]["idioma"], r["n"]] for r in db.documentos.aggregate([
        {"$group": {"_id": {"tipo": "$tipo", "idioma": "$idioma"}, "n": {"$sum": 1}}},
        {"$sort": {"_id.tipo": 1, "_id.idioma": 1}}])]
    tabla(filas, ["Tipo de documento", "Idioma", "Documentos"])

    # ------------------------------------------------------------------ validación
    titulo("3. Schema validation (inserciones inválidas que deben fallar)")
    pruebas = [
        ("chunks", "embedding con 4 dimensiones", {
            "doc_id": ObjectId(), "juego_id": ObjectId(), "chunk_index": 0,
            "estrategia_chunking": "sentence-aware", "chunk_texto": "x",
            "embedding": [0.1, 0.2, 0.3, 0.4], "modelo": "m", "idioma": "es", "tipo": "lore",
            "plataformas": [], "generos": [], "fecha": datetime.now(), "fecha_ingesta": datetime.now()}),
        ("chunks", "estrategia no permitida", {
            "doc_id": ObjectId(), "juego_id": ObjectId(), "chunk_index": 0,
            "estrategia_chunking": "por-parrafos", "chunk_texto": "x",
            "embedding": [0.0] * 384, "modelo": "m", "idioma": "es", "tipo": "lore",
            "plataformas": [], "generos": [], "fecha": datetime.now(), "fecha_ingesta": datetime.now()}),
        ("documentos", "idioma 'fr' fuera del enum", {
            "juego_id": ObjectId(), "titulo": "t", "tipo": "lore", "idioma": "fr",
            "fecha": datetime.now(), "contenido_texto": "x",
            "fuente": {"nombre": "n", "url": "u", "licencia": "l"}, "fecha_ingesta": datetime.now()}),
        ("documentos", "fecha como cadena", {
            "juego_id": ObjectId(), "titulo": "t", "tipo": "lore", "idioma": "es",
            "fecha": "2024-03-15", "contenido_texto": "x",
            "fuente": {"nombre": "n", "url": "u", "licencia": "l"}, "fecha_ingesta": datetime.now()}),
        ("imagenes", "sin licencia ni autor", {
            "juego_id": ObjectId(), "ruta_archivo": "a.jpg", "url_origen": "https://x",
            "embedding": [0.0] * 512, "modelo": "clip"}),
        ("usuarios", "correo inválido", {
            "nombre": "x", "correo": "no-es-correo", "fecha_registro": datetime.now(),
            "historial_consultas": []}),
        ("consultas", "tipo de búsqueda desconocido", {
            "consulta": "x", "tipo_busqueda": "magia", "fecha": datetime.now(), "k": 5,
            "resultados": [], "latencia_ms": 1.0}),
    ]
    filas = []
    for coleccion, caso, doc in pruebas:
        try:
            res = db[coleccion].insert_one(doc)
            db[coleccion].delete_one({"_id": res.inserted_id})
            filas.append([coleccion, caso, "ACEPTADO (error)"])
        except WriteError as e:
            filas.append([coleccion, caso, f"rechazado (código {e.code})"])
    tabla(filas, ["Colección", "Caso inválido", "Resultado"])

    usuario = db.usuarios.find_one({"correo": "demo@gamerag.example"})
    uid = usuario["_id"] if usuario else None
    b.modelo_texto(), b.modelo_clip()  # cargar modelos antes de medir latencias

    # ------------------------------------------------------------------ patrones
    titulo("4. Patrón 1 / RF-01: búsqueda vectorial (sentence-aware, es)")
    q = "juegos de estrategia espacial con exploración de planetas"
    with b.Cronometro() as t:
        res = b.buscar_chunks(db, q, k=5, estrategia="sentence-aware", idioma="es")
    b.registrar_consulta(db, q, "vectorial", res, t.ms, 5, usuario_id=uid,
                         estrategia="sentence-aware", filtros={"idioma": "es"})
    print(f"Consulta: *{q}* ({t.ms:.0f} ms)\n")
    tabla([[i, f"{r['score']:.3f}", r["juego"]["titulo"], r["tipo"], corto(r["chunk_texto"])]
           for i, r in enumerate(res, 1)], ["#", "Score", "Juego", "Tipo", "Chunk"])

    titulo("5. RF-02: búsqueda vectorial con filtros (plataforma + fecha + idioma)")
    q = "historia oscura en un mundo de fantasía con jefes difíciles"
    desde = datetime(2015, 1, 1, tzinfo=timezone.utc)
    with b.Cronometro() as t:
        res = b.buscar_chunks(db, q, k=5, estrategia="semantic", idioma="es",
                              plataformas=["PlayStation 4"], fecha_desde=desde)
    b.registrar_consulta(db, q, "vectorial", res, t.ms, 5, usuario_id=uid, estrategia="semantic",
                         filtros={"idioma": "es", "plataformas": ["PlayStation 4"],
                                  "fecha_desde": desde})
    print(f"Consulta: *{q}*, filtros: idioma=es, plataforma=PlayStation 4, fecha>=2015 ({t.ms:.0f} ms)\n")
    tabla([[i, f"{r['score']:.3f}", r["juego"]["titulo"], r["fecha"].date(),
            "PlayStation 4" in r["plataformas"]] for i, r in enumerate(res, 1)],
          ["#", "Score", "Juego", "Lanzamiento", "¿Tiene PS4?"])

    titulo("6. Patrón 6 / RF-03: búsqueda de texto completo ($text)")
    q = "naves espaciales galaxia"
    with b.Cronometro() as t:
        res = b.buscar_texto(db, q, k=5)
    b.registrar_consulta(db, q, "texto", res, t.ms, 5, usuario_id=uid)
    tabla([[i, f"{r['score']:.2f}", r["titulo"], r["idioma"]] for i, r in enumerate(res, 1)],
          ["#", "textScore", "Documento", "Idioma"])

    titulo("7. Patrón 3 / RF-04: búsqueda de imágenes con CLIP (texto → imagen)")
    q = "a spaceship flying in outer space"
    with b.Cronometro() as t:
        res = b.buscar_imagenes(db, texto=q, k=5)
    b.registrar_consulta(db, q, "imagen", res, t.ms, 5, usuario_id=uid)
    print(f"Consulta: *{q}* ({t.ms:.0f} ms)\n")
    tabla([[i, f"{r['score']:.3f}", r["juego"]["titulo"], r["ruta_archivo"], r["licencia"]]
           for i, r in enumerate(res, 1)], ["#", "Score", "Juego", "Archivo", "Licencia"])

    titulo("8. Patrón 2: documento completo con su juego e imágenes ($lookup)")
    doc = db.documentos.find_one({"tipo": "lore", "imagenes.0": {"$exists": True}})
    if doc:
        full = b.documento_completo(db, doc["_id"])
        print(f"- Documento: {full['titulo']} ({full['tipo']}, {full['idioma']})")
        print(f"- Juego: {full['juego']['titulo']} · {', '.join(full['juego']['plataformas'][:4])}")
        print(f"- Imágenes: {[i['ruta_archivo'] for i in full['imagenes']]}")
        print(f"- Fuente: {full['fuente']['url']} ({full['fuente']['licencia']})")

    titulo("9. Patrón 4 / RF-06: historial embebido del usuario")
    if uid:
        u = db.usuarios.find_one({"_id": uid}, {"historial_consultas": {"$slice": -5}, "nombre": 1})
        tabla([[h["fecha"].strftime("%Y-%m-%d %H:%M"), h["tipo_busqueda"], corto(h["consulta"], 60)]
               for h in u["historial_consultas"]], ["Fecha", "Tipo", "Consulta"])
        total = db.usuarios.aggregate([{"$match": {"_id": uid}},
                                       {"$project": {"n": {"$size": "$historial_consultas"}}}])
        print(f"\nEntradas en el historial: {next(total)['n']} (máximo {b.MAX_HISTORIAL}, se recorta con $slice)")


def main():
    db = get_db()
    salida = io.StringIO()
    with redirect_stdout(salida):
        verificar(db)
    texto = salida.getvalue()
    destino = RAIZ / "docs" / "evidencia" / "verificacion.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    # la consola de Windows puede no tener algunos caracteres (→); no debe fallar por eso
    sys.stdout.reconfigure(errors="replace")
    print(texto)
    print(f"\nReporte guardado en {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
