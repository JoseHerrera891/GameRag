# GameRAG: Plataforma multimodal de búsqueda y recomendación de videojuegos

Proyecto final de Bases de Datos No Relacionales (Universidad de Caldas).
Sistema RAG sobre MongoDB Atlas con búsqueda semántica de texto (reseñas, jugabilidad,
lore) y búsqueda de imágenes con CLIP.

**Informe final:** [docs/Informe_final_GameRAG.pdf](docs/Informe_final_GameRAG.pdf)

## Stack

| Elemento | Valor |
|---|---|
| Base de datos | MongoDB Atlas M0, MongoDB 8.0 |
| Lenguaje / API | Python 3.12 + FastAPI |
| Driver | pymongo 4.6+ |
| Embeddings de texto | `paraphrase-multilingual-MiniLM-L12-v2` (384 dim., coseno, español e inglés) |
| Embeddings de imagen | `clip-ViT-B-32` (512 dim., coseno) |
| LLM | Groq API: `openai/gpt-oss-120b` para responder y `qwen/qwen3.8-27b` como juez en la evaluación |

## Estructura

```
app/
  db.py          conexión compartida (lee .env)
  chunking.py    estrategias fixed-size, sentence-aware y semantic
  busqueda.py    $vectorSearch, $text, búsqueda de imágenes, registro de consultas
  rag.py         prompt con los chunks recuperados + llamada a Groq
  main.py        aplicación FastAPI
  routes/        endpoints /search, /rag y /users
scripts/
  recolectar_datos.py  descarga el corpus de Wikipedia/Wikidata/Commons -> data/
  init_db.py           colecciones + $jsonSchema + índices + índices vectoriales
  ingest.py            chunking + embeddings + carga a MongoDB
  verificar_db.py      evidencia: conteos, índices, validación y consultas de ejemplo
  evaluate.py          experimento de chunking con las 10 consultas de prueba
  evaluar_rag.py       genera la respuesta del RAG para cada consulta y estrategia
  calificar_rag.py     califica esas respuestas (cobertura + juez LLM)
  tabla_calidad.py     agrega la tabla de calidad a experimento_chunking.md
  analisis_chunks.py   cantidad y longitud promedio de los chunks por estrategia
  demo_api.py          evidencia de la demo: llama a la API y guarda las respuestas
data/
  juegos.json                metadatos de cada juego (Wikidata)
  documentos/documentos.json secciones de artículos clasificadas por tipo
  imagenes.json              manifiesto de imágenes con autor y licencia
  imagenes/                  archivos de imagen
  consultas_prueba.json      las 10 consultas del experimento de chunking
docs/
  Informe_final_GameRAG.pdf  informe final del proyecto
  evidencia/
    verificacion.md          salida de verificar_db.py
    experimento_chunking.md  recuperación, calidad de respuestas y conclusión
    respuestas_rag.json      las 30 respuestas del experimento
    calificaciones_rag.json  sus calificaciones
    demo_api.md              salida de demo_api.py
    consultas_imagen/        imágenes usadas como consulta en la demo
```

## Puesta en marcha

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # completar MONGO_URI
python scripts/descargar_modelos.py
python scripts/init_db.py        # colecciones, validadores e índices (también los vectoriales)
python scripts/ingest.py         # carga el corpus ya incluido en data/ (--reset para recargar)
python scripts/verificar_db.py   # genera docs/evidencia/verificacion.md
```

`scripts/recolectar_datos.py` solo hace falta si se quiere regenerar `data/`.

## API

```bash
uvicorn app.main:app --reload    # documentación interactiva en http://localhost:8000/docs
```

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/search` | Formulario. `modo=vectorial` (chunks, con filtros `estrategia`, `idioma`, `plataformas`, `generos`, `tipo`, `fecha_desde`, `fecha_hasta`), `modo=texto` (índice `$text`) o `modo=imagen` (CLIP). Si se adjunta `imagen` busca imágenes similares; con `consulta` e `imagen` a la vez la búsqueda es multimodal. |
| POST | `/rag` | JSON `{"pregunta", "k", "estrategia", ...filtros}`. Recupera los chunks y Groq responde citando las fuentes `[n]`. Requiere `GROQ_API_KEY`. |
| GET | `/users` | Lista de usuarios (para obtener un `usuario_id`). |
| GET | `/users/{id}/history` | Últimas 20 consultas del usuario. |
| GET | `/health` | Estado de la conexión y conteo de colecciones. |

Cada búsqueda se guarda en `consultas` y, si se envía `usuario_id`, en el historial del usuario.

```bash
curl -X POST localhost:8000/search -F "consulta=juego de terror en el espacio" -F idioma=es -F k=3
curl -X POST localhost:8000/search -F "imagen=@data/imagenes/hades_1.png" -F k=3
curl -X POST localhost:8000/rag -H "Content-Type: application/json" -d '{"pregunta": "¿De qué trata Hollow Knight?"}'
```

## Fuentes de datos y licencias

| Fuente | Uso | Licencia |
|---|---|---|
| Wikipedia en español e inglés | Texto de los documentos (resumen, lore, jugabilidad, reseña/recepción, desarrollo) | CC BY-SA 4.0 |
| Wikidata | Metadatos de juegos: desarrolladores, distribuidores, géneros, plataformas, fecha | CC0 |
| Wikipedia | Imágenes: una portada o logo por juego, revisada a mano (`scripts/reemplazar_imagenes.py`) | Uso legítimo con fines académicos; enlace de origen y titular guardados en `imagenes` |

Cada documento guarda la URL del artículo, el id de revisión y la licencia (`fuente`).
Cada imagen guarda `url_origen`, `autor` y `licencia`. No se usan reseñas ni capturas de
portales comerciales con derechos reservados.

## Modelo de datos

| Colección | Contenido | Relaciones |
|---|---|---|
| `juegos` | Ficha del juego: título, fecha de lanzamiento, desarrolladores, géneros, plataformas | — |
| `documentos` | Una sección de texto (resumen, lore, jugabilidad, reseña, desarrollo) en un idioma | `juego_id` → juegos; `imagenes[]` → imagenes |
| `chunks` | Fragmento vectorizado (384) con su estrategia; copia los campos de filtro | `doc_id` → documentos, `juego_id` → juegos |
| `imagenes` | Imagen con embedding CLIP (512), autor y licencia | `juego_id` → juegos |
| `usuarios` | Perfil + `historial_consultas` embebido (últimas 20, `$push` + `$slice`) | — |
| `consultas` | Log de cada búsqueda: filtros, resultados con `score` y `rank`, latencia, respuesta LLM | `usuario_id` → usuarios |

Los metadatos del juego viven una sola vez en `juegos`. Para que `$vectorSearch` pueda
filtrar sin `$lookup`, cada chunk lleva una copia de `idioma`, `tipo`, `plataformas`,
`generos` y `fecha` (fecha de lanzamiento del juego).

## Índices

| Colección | Índice | Campos |
|---|---|---|
| documentos | `idx_fecha_idioma` | `{fecha: 1, idioma: 1}` |
| documentos | `idx_texto` | texto sobre `titulo` (peso 5) y `contenido_texto`; stemming según `idioma` |
| documentos | `idx_juego_tipo_idioma` | `{juego_id: 1, tipo: 1, idioma: 1}` |
| chunks | `idx_doc_estrategia` | `{doc_id: 1, estrategia_chunking: 1, chunk_index: 1}` |
| chunks | `vector_index` (Vector Search) | `embedding` 384 coseno + filtros `estrategia_chunking`, `idioma`, `plataformas`, `generos`, `fecha`, `tipo`, `juego_id` |
| imagenes | `vector_index_img` (Vector Search) | `embedding` 512 coseno + filtros `juego_id`, `etiquetas` |
| imagenes | `idx_juego` | `{juego_id: 1}` |
| juegos | `idx_slug` (único), `idx_plataforma_fecha` | |
| usuarios | `idx_correo` (único) | |
| consultas | `idx_usuario_fecha`, `idx_experimento` | |

## Chunking

| Estrategia | Parámetros |
|---|---|
| fixed-size | 256 tokens, traslape de 32 tokens |
| sentence-aware | máx. 5 oraciones, traslape de 1 oración, máx. 256 tokens |
| semantic | corte cuando la similitud coseno entre oraciones vecinas (con ventana ±1) < umbral; máx. 256 tokens |

Los tokens se cuentan con el tokenizador del modelo de embeddings. El modelo trae
`max_seq_length = 128`; se amplía a 258 (su arquitectura XLM-R admite 512 posiciones)
para que lea completos los chunks de 256 tokens y no los trunque.

## Experimento y evidencias

```bash
python scripts/evaluate.py        # recuperación: Hit@5, MRR y Precision@5 por estrategia
python scripts/evaluar_rag.py     # 10 consultas x 3 estrategias = 30 respuestas del RAG
python scripts/calificar_rag.py   # cobertura, abstenciones, idioma y notas del juez (1 a 5)
python scripts/tabla_calidad.py   # agrega la tabla de calidad a experimento_chunking.md
python scripts/analisis_chunks.py # cantidad y longitud promedio de los chunks
python scripts/demo_api.py        # con la API corriendo: genera docs/evidencia/demo_api.md
```

Todas las ejecuciones quedan también en la colección `consultas` (con `consulta_prueba_id`,
`metricas` y, en las de RAG, `respuesta_llm`).

Resumen (k = 5, 10 consultas; detalle en
[experimento_chunking.md](docs/evidencia/experimento_chunking.md)):

| Estrategia | Hit@5 | MRR | Cobertura | Correcta (1-5) | Fiel (1-5) | Completa (1-5) |
|---|---|---|---|---|---|---|
| fixed-size | 0.80 | 0.68 | 0.58 | 3.6 | 5.0 | 3.5 |
| **sentence-aware** | **1.00** | **0.93** | **0.78** | **4.2** | 4.7 | **4.2** |
| semantic | 1.00 | 0.93 | 0.68 | 3.9 | 5.0 | 3.9 |

sentence-aware da las mejores respuestas y es la estrategia por defecto de la API. Ejemplos
reales de búsqueda semántica, filtros híbridos, búsqueda de imágenes (texto, imagen y
multimodal), RAG complejo y la misma consulta con las tres
estrategias en [demo_api.md](docs/evidencia/demo_api.md).
