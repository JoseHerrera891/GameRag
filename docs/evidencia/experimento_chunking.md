# Experimento de chunking (k = 5, 10 consultas)

## Resumen por estrategia

| Estrategia | Hit@k | MRR | Precision@k | Latencia media (ms) | Chunks |
|---|---|---|---|---|---|
| fixed-size | 0.80 | 0.68 | 0.40 | 160 | 2589 |
| sentence-aware | 1.00 | 0.93 | 0.54 | 116 | 4146 |
| semantic | 1.00 | 0.93 | 0.54 | 124 | 3808 |

## Detalle por consulta

| Consulta | Estrategia | Hit | RR | P@k | Juego top-1 | Score top-1 |
|---|---|---|---|---|---|---|
| Q01 | fixed-size | 1 | 1.00 | 0.20 | Stellaris | 0.892 |
| Q01 | sentence-aware | 1 | 1.00 | 0.40 | Stellaris | 0.877 |
| Q01 | semantic | 1 | 1.00 | 0.60 | Stellaris | 0.875 |
| Q02 | fixed-size | 0 | 0.00 | 0.00 | Final Fantasy VII | 0.735 |
| Q02 | sentence-aware | 1 | 1.00 | 0.80 | Elden Ring | 0.789 |
| Q02 | semantic | 1 | 1.00 | 0.80 | Elden Ring | 0.775 |
| Q03 | fixed-size | 1 | 1.00 | 0.60 | Outer Wilds | 0.836 |
| Q03 | sentence-aware | 1 | 1.00 | 0.60 | Outer Wilds | 0.848 |
| Q03 | semantic | 1 | 1.00 | 0.60 | Outer Wilds | 0.848 |
| Q04 | fixed-size | 1 | 0.50 | 0.40 | Homeworld | 0.799 |
| Q04 | sentence-aware | 1 | 1.00 | 0.60 | Subnautica | 0.814 |
| Q04 | semantic | 1 | 1.00 | 0.40 | Subnautica | 0.841 |
| Q05 | fixed-size | 1 | 0.25 | 0.40 | God of War | 0.789 |
| Q05 | sentence-aware | 1 | 1.00 | 0.40 | Sekiro: Shadows Die Twice | 0.811 |
| Q05 | semantic | 1 | 1.00 | 0.40 | Sekiro: Shadows Die Twice | 0.808 |
| Q06 | fixed-size | 1 | 1.00 | 0.80 | Stardew Valley | 0.791 |
| Q06 | sentence-aware | 1 | 1.00 | 0.80 | Stardew Valley | 0.831 |
| Q06 | semantic | 1 | 1.00 | 0.60 | Stardew Valley | 0.804 |
| Q07 | fixed-size | 1 | 1.00 | 0.40 | Baldur's Gate III | 0.762 |
| Q07 | sentence-aware | 1 | 1.00 | 0.60 | Baldur's Gate III | 0.776 |
| Q07 | semantic | 1 | 1.00 | 0.60 | Baldur's Gate III | 0.776 |
| Q08 | fixed-size | 0 | 0.00 | 0.00 | Stellaris | 0.773 |
| Q08 | sentence-aware | 1 | 1.00 | 0.20 | Kerbal Space Program | 0.853 |
| Q08 | semantic | 1 | 1.00 | 0.20 | Kerbal Space Program | 0.853 |
| Q09 | fixed-size | 1 | 1.00 | 0.80 | Hollow Knight | 0.805 |
| Q09 | sentence-aware | 1 | 1.00 | 0.80 | Hollow Knight | 0.840 |
| Q09 | semantic | 1 | 1.00 | 0.80 | Hollow Knight | 0.816 |
| Q10 | fixed-size | 1 | 1.00 | 0.40 | 0 A.D. | 0.785 |
| Q10 | sentence-aware | 1 | 0.25 | 0.20 | Freeciv | 0.821 |
| Q10 | semantic | 1 | 0.33 | 0.40 | Baldur's Gate III | 0.801 |

<!-- calidad -->
## Calidad de las respuestas del RAG

Cada consulta se respondió con `openai/gpt-oss-120b` usando los 5 chunks recuperados con cada estrategia (`scripts/evaluar_rag.py`) y se calificó con `scripts/calificar_rag.py`: cobertura y abstenciones se calculan automáticamente; correcta, fiel y completa (de 1 a 5) las pone un juez distinto al modelo que responde (`qwen/qwen3.8-27b`), comparando con la `respuesta_esperada`.

| Estrategia | Hit@5 | MRR | Cobertura (0-1) | Correcta (1-5) | Fiel (1-5) | Completa (1-5) | Sin información | Idioma correcto | Latencia RAG (ms) |
|---|---|---|---|---|---|---|---|---|---|
| fixed-size | 0.80 | 0.68 | 0.58 | 3.6 | 5.0 | 3.5 | 3/10 | 9/10 | 6465 |
| sentence-aware | 1.00 | 0.93 | 0.78 | 4.2 | 4.7 | 4.2 | 1/10 | 9/10 | 4939 |
| semantic | 1.00 | 0.93 | 0.68 | 3.9 | 5.0 | 3.9 | 2/10 | 9/10 | 5571 |

La latencia RAG incluye la búsqueda y la generación en Groq; la de recuperación sola está en el resumen de arriba.

### Detalle por consulta

| Consulta | Estrategia | Cobertura | Correcta | Fiel | Completa | Sin info | Idioma | Comentario del juez |
|---|---|---|---|---|---|---|---|---|
| Q01 | fixed-size | 0.33 | 3 | 5 | 2 | no | ok | La respuesta es fiel al contexto y correcta para Stellaris, pero omite Homeworld y EVE Online, que son parte de la respuesta esperada. |
| Q01 | sentence-aware | 0.33 | 3 | 5 | 2 | no | ok | La respuesta es fiel al contexto y menciona correctamente a Stellaris, pero omite Homeworld y EVE Online que están en la respuesta esperada, reduciendo su completitud. |
| Q01 | semantic | 0.33 | 2 | 5 | 2 | no | ok | La respuesta es fiel al contexto pero omite Homeworld y EVE Online, que son parte de la respuesta esperada, limitándose solo a Stellaris. |
| Q02 | fixed-size | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que no contiene la información) pero no responde a la pregunta, por lo que es incorrecta e incompleta. |
| Q02 | sentence-aware | 1.00 | 3 | 2 | 4 | no | ok | La respuesta inventa términos como 'Semiluz' y 'fuente de la gracia' que no están en el contexto, y omite el objetivo clave de reunir las Grandes Runas mencionado en la respuesta esperada. |
| Q02 | semantic | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que efectivamente no contiene la trama) pero no responde a la pregunta, por lo que es incorrecta e incompleta. |
| Q03 | fixed-size | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego (Outer Wilds) y los detalles clave (bucle de 22 minutos, supernova) basándose fielmente en el contexto proporcionado. |
| Q03 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego (Outer Wilds) basándose en el contexto proporcionado, que describe el bucle de 22 minutos y la explosión del sol. |
| Q03 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego (Outer Wilds) y los hechos clave (bucle de 22 minutos, supernova) basándose fielmente en el contexto proporcionado. |
| Q04 | fixed-size | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego Subnautica basándose en el contexto proporcionado, cumpliendo con todos los requisitos de la pregunta. |
| Q04 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado basándose en los hechos presentes en el contexto. |
| Q04 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado basándose fielmente en el contexto proporcionado. |
| Q05 | fixed-size | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que efectivamente no contiene la mecánica de postura/desvíos, solo lore y personajes), pero falla en responder la pregunta, por lo que es incorrecta e incompleta. |
| Q05 | sentence-aware | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que efectivamente no contiene la información) pero incorrecta y no responde a la pregunta, ya que el contexto sí menciona al juego (Sekiro) aunque no detalle el combate. |
| Q05 | semantic | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que efectivamente no contiene la información) pero incorrecta y no responde a la pregunta, ya que el contexto sí identifica el juego (Sekiro) aunque no detalle el combate. |
| Q06 | fixed-size | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado basándose en los hechos presentes en el contexto. |
| Q06 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego y se apoya en el contexto proporcionado. |
| Q06 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado basándose en los hechos presentes en el contexto. |
| Q07 | fixed-size | 1.00 | 5 | 5 | 5 | no | ok | La respuesta es correcta, fiel al contexto y completa, ya que detalla la recepción positiva y enumera todos los premios ganados, superando incluso la especificidad de la respuesta esperada al incluir las cinco ceremonias mencionadas en el texto. |
| Q07 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta es correcta, fiel al contexto y completa, ya que confirma la recepción positiva implícita en los premios y detalla específicamente los galardones de Juego del Año 2023 solicitados. |
| Q07 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta es correcta, fiel al contexto y completa, ya que detalla la recepción comercial y los premios específicos mencionados en el texto, superando incluso la brevedad de la respuesta esperada. |
| Q08 | fixed-size | 0.00 | 1 | 5 | 1 | sí | ok | La respuesta es fiel al contexto (que efectivamente no contiene la información) pero incorrecta respecto a la realidad y no responde a la pregunta. |
| Q08 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego (Kerbal Space Program) y sus características clave (diseño de cohetes, física realista) basándose fielmente en el contexto proporcionado. |
| Q08 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado y se apoya en el contexto proporcionado, aunque el contexto no menciona explícitamente el nombre del juego, la identificación es correcta según la respuesta esperada. |
| Q09 | fixed-size | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego (Hollow Knight) basándose en el contexto proporcionado, que describe a un guerrero insectoide silencioso explorando Hallownest. |
| Q09 | sentence-aware | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego solicitado basándose en el contexto proporcionado. |
| Q09 | semantic | 1.00 | 5 | 5 | 5 | no | ok | La respuesta identifica correctamente el juego 'Hollow Knight' basándose en el contexto proporcionado, que describe al caballero silencioso explorando Hallownest. |
| Q10 | fixed-size | 0.50 | 5 | 5 | 5 | no | NO | La respuesta identifica correctamente el juego 0 A.D. y sus características clave (RTS, gratuito, open-source, civilizaciones antiguas) basándose en el contexto proporcionado. |
| Q10 | sentence-aware | 0.50 | 5 | 5 | 5 | no | NO | La respuesta identifica correctamente el juego 0 A.D. basándose en el contexto proporcionado, cumpliendo con todos los criterios de la pregunta. |
| Q10 | semantic | 0.50 | 5 | 5 | 5 | no | NO | La respuesta identifica correctamente el juego 0 A.D. y sus características clave (RTS, gratuito, código abierto, civilizaciones antiguas) basándose fielmente en el contexto proporcionado. |
<!-- /calidad -->

<!-- chunks -->
## Chunks generados por estrategia

Calculado con un `$group` sobre la colección `chunks` (`scripts/analisis_chunks.py`). Los tokens son del tokenizador del modelo de embeddings.

| Estrategia | Chunks | Chunks por documento | Tokens promedio | Tokens mín – máx | Caracteres promedio |
|---|---|---|---|---|---|
| fixed-size | 2589 | 5.1 | 234 | 33 – 258 | 999 |
| sentence-aware | 4146 | 8.1 | 158 | 17 – 407 | 676 |
| semantic | 3808 | 7.4 | 141 | 5 – 407 | 604 |

- **fixed-size** produce los chunks más largos (234 tokens en promedio): llena cada ventana hasta 256 tokens sin mirar dónde termina una idea, así que cada chunk mezcla más temas. Es la causa de la dilución de su embedding que se ve en Q02, Q04 y Q08.
- **sentence-aware** genera más chunks (4146, 8.1 por documento) y más cortos (158 tokens): el límite de 5 oraciones corta antes de llegar a 256 tokens y la oración de solapamiento repite contenido entre chunks vecinos.
- **semantic** queda en medio en cantidad (3808) pero tiene los chunks más cortos en promedio (141 tokens) y la mayor variación (desde 5 tokens): corta donde cambia el tema, sin importar cuántas oraciones lleve.

Chunks más cortos y enfocados recuperan mejor el pasaje exacto, a cambio de más documentos en la colección: sentence-aware tiene un 60 % más de chunks que fixed-size.

**Chunks de más de 256 tokens.** En sentence-aware (3) y semantic (2) son oraciones sueltas más largas que el límite, como una lista de personajes de Final Fantasy VII en una sola oración. Estas estrategias nunca cortan dentro de una oración, así que la oración queda entera en su chunk y el modelo solo lee sus primeros 256 tokens al vectorizarla. En fixed-size el máximo pasa de 256 a 258 porque el texto del chunk se reconstruye y se vuelve a tokenizar, lo que puede cambiar uno o dos tokens en los bordes.
<!-- /chunks -->

## Conclusión

**sentence-aware es la mejor estrategia para GameRAG**, y es la que usa la API por defecto.

- **Recuperación.** sentence-aware y semantic empatan (Hit@5 = 1.00, MRR = 0.93), mientras que
  fixed-size queda atrás (Hit@5 = 0.80, MRR = 0.68). Cortar por número de tokens parte oraciones a la
  mitad y mezcla temas en un mismo chunk, lo que diluye su embedding: en Q02, Q04 y Q08 el primer
  resultado de fixed-size es de otro juego.
- **Calidad de la respuesta.** Aquí sí se separan: sentence-aware obtiene la mejor cobertura (0.78),
  corrección (4.2) y completitud (4.2), y es la que menos veces responde "no hay información" (1/10).
  Recuperar el juego correcto no basta; el chunk tiene que contener el pasaje que responde, y los
  bloques de 5 oraciones con solapamiento parecen conservar mejor ese pasaje completo. Una explicación
  probable para semantic es que su umbral corta donde cambia el vocabulario aunque siga la misma idea,
  y la oración de solapamiento de sentence-aware evita perder contexto en el borde.
- **Fidelidad.** Las tres estrategias son fieles (4.7 a 5.0): cuando el contexto no alcanza, el
  modelo lo dice en lugar de inventar. La única nota baja (Q02 con sentence-aware) es una respuesta
  que añadió términos del juego que no estaban en los chunks.
- **Costo.** sentence-aware genera más chunks (4146 frente a 3808 de semantic y 2589 de fixed-size),
  es decir, más almacenamiento en Atlas; con este corpus la diferencia es pequeña y compensa la mejora.
  semantic además necesita calcular embeddings de cada oración al dividir, lo que hace la ingesta más lenta.

### Fallos que no dependen del chunking

- **Q05 (combate de Sekiro)** falla con las tres estrategias. La sección de jugabilidad de Sekiro solo
  existe en inglés y la consulta en español filtra por `idioma = es`, así que el pasaje correcto nunca
  es candidato. Es un hueco del corpus; se resolvería quitando el filtro de idioma (el modelo de
  embeddings es multilingüe) o agregando la fuente en español.
- **Q10 (consulta en inglés)** se respondió en español con las tres estrategias, aunque los chunks
  estaban en inglés. Es un problema del prompt, que está escrito en español; la consulta no tiene
  palabras interrogativas y el modelo no detecta su idioma.
- **Latencia.** La búsqueda tarda entre 0.1 y 0.2 s; la respuesta completa del RAG, entre 5 y 6.5 s.
  Casi todo es la generación en Groq, que además limita las peticiones en el plan gratuito.

### Limitaciones del experimento

- Son solo 10 consultas, así que una consulta cambia el promedio en 0.1; las diferencias entre
  sentence-aware y semantic son indicativas, no concluyentes.
- La relevancia de la recuperación se midió por juego (un chunk cuenta si es del juego esperado), no
  por pasaje. Por eso Hit@5 puede ser 1.00 aunque la respuesta diga que no hay información, como en Q05:
  la métrica de cobertura y las notas del juez corrigen esa visión optimista.
- El juez también es un LLM (`qwen/qwen3.8-27b`). Se usó un modelo distinto al que responde para
  evitar que se califique a sí mismo, con temperatura 0, pero sus notas pueden tener sesgos; en una
  primera corrida se equivocó al evaluar el idioma, por lo que ese criterio se pasó a una regla automática.
- Solo se probó un umbral de semantic (0.75); otros valores (0.80 o 0.85) podrían cambiar su resultado.
