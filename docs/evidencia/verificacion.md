# Verificación de la base de datos GameRAG

- Fecha: 2026-12-07 22:52 UTC
- Servidor: MongoDB 8.0.40-patch-1d3ae863dea (Atlas, host `ac-te5utjg-shard-00-01…`)
- Base de datos: `gamerag`

## 1. Colecciones, documentos e índices

| Colección | Documentos | $jsonSchema | Índices | Índices vectoriales |
|---|---|---|---|---|
| juegos | 52 | sí | _id_, idx_slug, idx_plataforma_fecha | - |
| documentos | 512 | sí | _id_, idx_fecha_idioma, idx_texto, idx_juego_tipo_idioma | - |
| chunks | 10543 | sí | _id_, idx_doc_estrategia | vector_index (READY) |
| imagenes | 140 | sí | _id_, idx_juego | vector_index_img (READY) |
| usuarios | 3 | sí | _id_, idx_correo | - |
| consultas | 34 | sí | _id_, idx_usuario_fecha, idx_experimento | - |

## 2. Volumen del corpus

| Estrategia | Idioma | Chunks | Tokens promedio |
|---|---|---|---|
| fixed-size | en | 1596 | 235.6 |
| fixed-size | es | 993 | 230.3 |
| semantic | en | 2337 | 142.9 |
| semantic | es | 1471 | 138.6 |
| sentence-aware | en | 2609 | 156.3 |
| sentence-aware | es | 1537 | 161.0 |

| Tipo de documento | Idioma | Documentos |
|---|---|---|
| desarrollo | en | 78 |
| desarrollo | es | 49 |
| jugabilidad | en | 49 |
| jugabilidad | es | 46 |
| lore | en | 41 |
| lore | es | 40 |
| resena | en | 70 |
| resena | es | 41 |
| resumen | en | 50 |
| resumen | es | 48 |

## 3. Schema validation (inserciones inválidas que deben fallar)

| Colección | Caso inválido | Resultado |
|---|---|---|
| chunks | embedding con 4 dimensiones | rechazado (código 121) |
| chunks | estrategia no permitida | rechazado (código 121) |
| documentos | idioma 'fr' fuera del enum | rechazado (código 121) |
| documentos | fecha como cadena | rechazado (código 121) |
| imagenes | sin licencia ni autor | rechazado (código 121) |
| usuarios | correo inválido | rechazado (código 121) |
| consultas | tipo de búsqueda desconocido | rechazado (código 121) |

## 4. Patrón 1 / RF-01: búsqueda vectorial (sentence-aware, es)

Consulta: *juegos de estrategia espacial con exploración de planetas* (133 ms)

| # | Score | Juego | Tipo | Chunk |
|---|---|---|---|---|
| 1 | 0.868 | Elite: Dangerous | jugabilidad | Se basa en la generación por procedimientos de acuerdo con los modelos científicos reales… |
| 2 | 0.852 | No Man's Sky | jugabilidad | Mediante la exploración, los jugadores recopilan información sobre los planetas que podrá… |
| 3 | 0.844 | Stellaris | jugabilidad | Stellaris es un juego de gran estrategia en tiempo real ambientado en el espacio en el añ… |
| 4 | 0.838 | Outer Wilds | lore | El jugador toma el papel de un explorador espacial alienígena que se prepara para su prim… |
| 5 | 0.837 | Doom | resumen | Los jugadores toman el papel de un marine espacial sin nombre mientras lucha contra las f… |

## 5. RF-02: búsqueda vectorial con filtros (plataforma + fecha + idioma)

Consulta: *historia oscura en un mundo de fantasía con jefes difíciles*, filtros: idioma=es, plataforma=PlayStation 4, fecha>=2015 (117 ms)

| # | Score | Juego | Lanzamiento | ¿Tiene PS4? |
|---|---|---|---|---|
| 1 | 0.773 | Hollow Knight | 2017-02-24 | True |
| 2 | 0.759 | Cuphead | 2017-09-29 | True |
| 3 | 0.757 | The Witcher 3: Wild Hunt | 2015-05-19 | True |
| 4 | 0.755 | Cyberpunk 2077 | 2020-12-10 | True |
| 5 | 0.755 | Hollow Knight | 2017-02-24 | True |

## 6. Patrón 6 / RF-03: búsqueda de texto completo ($text)

| # | textScore | Documento | Idioma |
|---|---|---|---|
| 1 | 2.51 | Homeworld: Historia | es |
| 2 | 2.49 | Elite: Dangerous: Sistema de juego | es |
| 3 | 2.35 | Mass Effect 2: Personajes | es |
| 4 | 2.33 | StarCraft II: Wings of Liberty: Historia | es |
| 5 | 2.25 | Stellaris: Modo de juego | es |

## 7. Patrón 3 / RF-04: búsqueda de imágenes con CLIP (texto → imagen)

Consulta: *a spaceship flying in outer space* (145 ms)

| # | Score | Juego | Archivo | Licencia |
|---|---|---|---|---|
| 1 | 0.638 | EVE Online | data/imagenes/eve-online_1.png | CC BY-SA 3.0 |
| 2 | 0.637 | FTL: Faster Than Light | data/imagenes/ftl-faster-than-light_1.jpg | Public domain |
| 3 | 0.635 | No Man's Sky | data/imagenes/no-man-s-sky_2.jpg | CC BY-SA 2.0 |
| 4 | 0.632 | No Man's Sky | data/imagenes/no-man-s-sky_3.png | CC0 |
| 5 | 0.631 | Elite: Dangerous | data/imagenes/elite-dangerous_1.png | CC BY-SA 4.0 |

## 8. Patrón 2: documento completo con su juego e imágenes ($lookup)

- Documento: Elden Ring: Sinopsis (lore, es)
- Juego: Elden Ring · Microsoft Windows, PlayStation 4, Xbox Series X|S
- Imágenes: ['data/imagenes/elden-ring_1.jpg', 'data/imagenes/elden-ring_2.png', 'data/imagenes/elden-ring_3.jpg']
- Fuente: https://es.wikipedia.org/wiki/Elden_Ring (CC BY-SA 4.0)

## 9. Patrón 4 / RF-06: historial embebido del usuario

| Fecha | Tipo | Consulta |
|---|---|---|
| 2026-12-07 22:51 | imagen | a spaceship flying in outer space |
| 2026-12-07 22:52 | vectorial | juegos de estrategia espacial con exploración de planetas |
| 2026-12-07 22:52 | vectorial | historia oscura en un mundo de fantasía con jefes difíciles |
| 2026-12-07 22:52 | texto | naves espaciales galaxia |
| 2026-12-07 22:52 | imagen | a spaceship flying in outer space |

Entradas en el historial: 8 (máximo 20, se recorta con $slice)
