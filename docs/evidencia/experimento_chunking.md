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
