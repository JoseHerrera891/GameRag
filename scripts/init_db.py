"""
Inicializa la base de datos de GameRAG en MongoDB Atlas.

Crea (o actualiza, si ya existen) las 6 colecciones con su $jsonSchema,
los índices estándar y los dos índices de Atlas Vector Search.
Es idempotente: se puede ejecutar varias veces.

Uso:
    python scripts/init_db.py           # crea/actualiza
    python scripts/init_db.py --reset   # BORRA las colecciones y las vuelve a crear
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pymongo import ASCENDING, DESCENDING, TEXT
from pymongo.errors import OperationFailure
from pymongo.operations import SearchIndexModel

from app.db import CLIP_DIM, EMBEDDING_DIM, get_client, get_db

IDIOMAS = ["es", "en"]
TIPOS_DOC = ["resumen", "lore", "jugabilidad", "resena", "desarrollo"]
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
TIPOS_BUSQUEDA = ["vectorial", "texto", "imagen", "rag"]
MAX_HISTORIAL = 20

STR = {"bsonType": "string"}
STR_NO_VACIO = {"bsonType": "string", "minLength": 1}
FECHA = {"bsonType": "date"}
OID = {"bsonType": "objectId"}
LISTA_STR = {"bsonType": "array", "items": STR}


def vector(dim):
    return {"bsonType": "array", "minItems": dim, "maxItems": dim,
            "items": {"bsonType": "double"}}


ESQUEMAS = {
    # ------------------------------------------------------------------ juegos
    "juegos": {
        "bsonType": "object",
        "required": ["slug", "titulo", "fecha_lanzamiento", "desarrolladores",
                     "generos", "plataformas", "fuentes"],
        "properties": {
            "slug": {"bsonType": "string", "pattern": "^[a-z0-9-]+$"},
            "titulo": STR_NO_VACIO,
            "fecha_lanzamiento": FECHA,
            "desarrolladores": LISTA_STR,
            "distribuidores": LISTA_STR,
            "directores": LISTA_STR,
            "generos": LISTA_STR,
            "plataformas": LISTA_STR,
            "modos_juego": LISTA_STR,
            "wikidata_id": {"bsonType": "string", "pattern": "^Q[0-9]+$"},
            "fuentes": {"bsonType": "object"},
        },
    },
    # -------------------------------------------------------------- documentos
    "documentos": {
        "bsonType": "object",
        "required": ["juego_id", "titulo", "tipo", "idioma", "fecha",
                     "contenido_texto", "fuente", "fecha_ingesta"],
        "properties": {
            "juego_id": OID,
            "juego_titulo": STR,  # copia desnormalizada para mostrar resultados
            "titulo": STR_NO_VACIO,
            "tipo": {"enum": TIPOS_DOC},
            "idioma": {"enum": IDIOMAS},
            "fecha": FECHA,  # fecha de lanzamiento del juego (campo de filtro)
            "contenido_texto": STR_NO_VACIO,
            "fuente": {
                "bsonType": "object",
                "required": ["nombre", "url", "licencia"],
                "properties": {"nombre": STR, "url": STR, "licencia": STR,
                               "revision_id": {"bsonType": ["int", "long"]},
                               "fecha_revision": FECHA},
            },
            "imagenes": {"bsonType": "array", "items": OID},
            # metadatos variables según el tipo de documento (esquema flexible)
            "metadatos": {"bsonType": "object"},
            "fecha_ingesta": FECHA,
        },
    },
    # ------------------------------------------------------------------ chunks
    "chunks": {
        "bsonType": "object",
        "required": ["doc_id", "juego_id", "chunk_index", "estrategia_chunking",
                     "chunk_texto", "embedding", "modelo", "idioma", "tipo",
                     "plataformas", "generos", "fecha", "fecha_ingesta"],
        "properties": {
            "doc_id": OID,
            "juego_id": OID,
            "chunk_index": {"bsonType": "int", "minimum": 0},
            "estrategia_chunking": {"enum": ESTRATEGIAS},
            "parametros_chunking": {"bsonType": "object"},
            "chunk_texto": STR_NO_VACIO,
            "num_tokens": {"bsonType": "int", "minimum": 1},
            "embedding": vector(EMBEDDING_DIM),
            "modelo": STR,
            # campos de filtro copiados del documento y del juego
            "idioma": {"enum": IDIOMAS},
            "tipo": {"enum": TIPOS_DOC},
            "plataformas": LISTA_STR,
            "generos": LISTA_STR,
            "fecha": FECHA,
            "fecha_ingesta": FECHA,
        },
    },
    # ---------------------------------------------------------------- imagenes
    "imagenes": {
        "bsonType": "object",
        "required": ["juego_id", "ruta_archivo", "url_origen", "autor", "licencia",
                     "embedding", "modelo"],
        "properties": {
            "juego_id": OID,
            "ruta_archivo": STR_NO_VACIO,
            "url_origen": {"bsonType": "string", "pattern": "^https://"},
            "descripcion": STR,
            "etiquetas": LISTA_STR,
            "autor": STR,
            "licencia": STR,
            "ancho": {"bsonType": "int"},
            "alto": {"bsonType": "int"},
            "embedding": vector(CLIP_DIM),
            "modelo": STR,
            "fecha_ingesta": FECHA,
        },
    },
    # ---------------------------------------------------------------- usuarios
    "usuarios": {
        "bsonType": "object",
        "required": ["nombre", "correo", "fecha_registro", "historial_consultas"],
        "properties": {
            "nombre": STR_NO_VACIO,
            "correo": {"bsonType": "string", "pattern": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"},
            "fecha_registro": FECHA,
            "preferencias": {
                "bsonType": "object",
                "properties": {"idioma": {"enum": IDIOMAS}, "plataformas": LISTA_STR},
            },
            # arreglo embebido y acotado: solo las últimas MAX_HISTORIAL consultas
            "historial_consultas": {
                "bsonType": "array",
                "maxItems": MAX_HISTORIAL,
                "items": {
                    "bsonType": "object",
                    "required": ["consulta_id", "fecha", "consulta", "tipo_busqueda"],
                    "properties": {
                        "consulta_id": OID,
                        "fecha": FECHA,
                        "consulta": STR_NO_VACIO,
                        "tipo_busqueda": {"enum": TIPOS_BUSQUEDA},
                        "estrategia_usada": {"enum": ESTRATEGIAS + [None]},
                    },
                },
            },
        },
    },
    # --------------------------------------------------------------- consultas
    "consultas": {
        "bsonType": "object",
        "required": ["consulta", "tipo_busqueda", "fecha", "k", "resultados", "latencia_ms"],
        "properties": {
            "usuario_id": {"bsonType": ["objectId", "null"]},
            "consulta": STR_NO_VACIO,
            "tipo_busqueda": {"enum": TIPOS_BUSQUEDA},
            "estrategia_chunking": {"enum": ESTRATEGIAS + [None]},
            "filtros": {"bsonType": "object"},
            "k": {"bsonType": "int", "minimum": 1},
            "resultados": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["rank", "score"],
                    "properties": {
                        "rank": {"bsonType": "int", "minimum": 1},
                        "score": {"bsonType": "double"},
                        "chunk_id": OID, "doc_id": OID, "juego_id": OID, "imagen_id": OID,
                    },
                },
            },
            "respuesta_llm": STR,
            "modelo_llm": STR,
            "latencia_ms": {"bsonType": ["int", "double"], "minimum": 0},
            "consulta_prueba_id": STR,  # id de la consulta del experimento (Q01..Q10)
            "metricas": {"bsonType": "object"},
            "fecha": FECHA,
        },
    },
}

INDICES = {
    "juegos": [
        ([("slug", ASCENDING)], {"name": "idx_slug", "unique": True}),
        ([("plataformas", ASCENDING), ("fecha_lanzamiento", DESCENDING)],
         {"name": "idx_plataforma_fecha"}),
    ],
    "documentos": [
        ([("fecha", ASCENDING), ("idioma", ASCENDING)], {"name": "idx_fecha_idioma"}),
        ([("titulo", TEXT), ("contenido_texto", TEXT)],
         # el campo "idioma" (es/en) define el stemming de cada documento
         {"name": "idx_texto", "weights": {"titulo": 5, "contenido_texto": 1},
          "default_language": "spanish", "language_override": "idioma"}),
        ([("juego_id", ASCENDING), ("tipo", ASCENDING), ("idioma", ASCENDING)],
         {"name": "idx_juego_tipo_idioma"}),
    ],
    "chunks": [
        ([("doc_id", ASCENDING), ("estrategia_chunking", ASCENDING), ("chunk_index", ASCENDING)],
         {"name": "idx_doc_estrategia"}),
    ],
    "imagenes": [
        ([("juego_id", ASCENDING)], {"name": "idx_juego"}),
    ],
    "usuarios": [
        ([("correo", ASCENDING)], {"name": "idx_correo", "unique": True}),
    ],
    "consultas": [
        ([("usuario_id", ASCENDING), ("fecha", DESCENDING)], {"name": "idx_usuario_fecha"}),
        ([("consulta_prueba_id", ASCENDING), ("estrategia_chunking", ASCENDING)],
         {"name": "idx_experimento"}),
    ],
}

INDICES_VECTORIALES = {
    "chunks": ("vector_index", {"fields": [
        {"type": "vector", "path": "embedding", "numDimensions": EMBEDDING_DIM,
         "similarity": "cosine"},
        {"type": "filter", "path": "estrategia_chunking"},
        {"type": "filter", "path": "idioma"},
        {"type": "filter", "path": "plataformas"},
        {"type": "filter", "path": "generos"},
        {"type": "filter", "path": "fecha"},
        {"type": "filter", "path": "tipo"},
        {"type": "filter", "path": "juego_id"},
    ]}),
    "imagenes": ("vector_index_img", {"fields": [
        {"type": "vector", "path": "embedding", "numDimensions": CLIP_DIM,
         "similarity": "cosine"},
        {"type": "filter", "path": "juego_id"},
        {"type": "filter", "path": "etiquetas"},
    ]}),
}


def crear_colecciones(db):
    existentes = set(db.list_collection_names())
    for nombre, esquema in ESQUEMAS.items():
        opciones = {"validator": {"$jsonSchema": esquema},
                    "validationLevel": "strict", "validationAction": "error"}
        if nombre in existentes:
            db.command({"collMod": nombre, **opciones})
            print(f"  validador actualizado: {nombre}")
        else:
            db.create_collection(nombre, **opciones)
            print(f"  colección creada:      {nombre}")


def crear_indices(db):
    for coleccion, indices in INDICES.items():
        for claves, opciones in indices:
            db[coleccion].create_index(claves, **opciones)
            print(f"  {coleccion}.{opciones['name']}")


def crear_indices_vectoriales(db, esperar=True):
    for coleccion, (nombre, definicion) in INDICES_VECTORIALES.items():
        existentes = {i["name"]: i for i in db[coleccion].list_search_indexes()}
        if nombre in existentes:
            db[coleccion].update_search_index(nombre, definicion)
            print(f"  {coleccion}.{nombre} (actualizado)")
        else:
            db[coleccion].create_search_index(
                SearchIndexModel(definition=definicion, name=nombre, type="vectorSearch"))
            print(f"  {coleccion}.{nombre} (creado)")
    if esperar:
        esperar_indices_vectoriales(db)


def esperar_indices_vectoriales(db, timeout=300):
    inicio = time.time()
    pendientes = dict(INDICES_VECTORIALES)
    while pendientes and time.time() - inicio < timeout:
        for coleccion, (nombre, _) in list(pendientes.items()):
            info = next(iter(db[coleccion].list_search_indexes(nombre)), {})
            if info.get("queryable") and info.get("status") == "READY":
                print(f"  {coleccion}.{nombre}: READY")
                pendientes.pop(coleccion)
        if pendientes:
            time.sleep(5)
    for coleccion, (nombre, _) in pendientes.items():
        print(f"  {coleccion}.{nombre}: todavía construyéndose (revisar en Atlas)")


def main():
    db = get_db()
    info = get_client().server_info()
    print(f"Conectado a '{db.name}' (MongoDB {info['version']})")

    if "--reset" in sys.argv:
        for nombre in ESQUEMAS:
            db.drop_collection(nombre)
        print("Colecciones eliminadas (--reset)")

    print("\nColecciones y validadores:")
    crear_colecciones(db)
    print("\nÍndices estándar:")
    crear_indices(db)
    print("\nÍndices de Atlas Vector Search:")
    try:
        crear_indices_vectoriales(db)
    except OperationFailure as e:
        print(f"  ! no se pudieron crear los índices vectoriales: {e}")
        print("    (requieren MongoDB Atlas; en local usar Atlas Local en Docker: mongodb/mongodb-atlas-local)")
    print("\nInicialización completa.")


if __name__ == "__main__":
    main()
