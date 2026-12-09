# Demo de la API de GameRAG

Salida real de `scripts/demo_api.py` contra la API local y MongoDB Atlas (última ejecución: 2026-12-08 22:37). Los fragmentos se recortan para leerlos.

<!-- seccion:busqueda -->
## Búsqueda semántica y filtros híbridos (`POST /search`)

La consulta se convierte en un vector de 384 dimensiones y `$vectorSearch` devuelve los chunks más similares. Los filtros se aplican dentro del índice vectorial (campos `filter`), antes de calcular la similitud, no después.

### 1. Búsqueda semántica sin filtros

La consulta no nombra el juego: se encuentra por significado.

```http
POST /search
{
  "consulta": "juego de supervivencia explorando un océano en un planeta alienígena",
  "k": 5,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 555.3 ms

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Subnautica | jugabilidad | es | 0.850 | Vehículos: El juego permite la creación de naves para facilitar la exploración profunda, incluyendo el Seamoth… |
| 2 | Stellaris | jugabilidad | es | 0.844 | El juego comienza por escoger una de las especies, su ética y sus tecnologías. La elección de una especie exót… |
| 3 | Subnautica | jugabilidad | en | 0.842 | Subnautica is a survival action-adventure game set in an open world environment and played from a first-person… |
| 4 | Outer Wilds | lore | es | 0.836 | El jugador toma el papel de un explorador espacial alienígena que se prepara para su primer vuelo en solitario… |
| 5 | Subnautica | jugabilidad | es | 0.824 | Subnautica es un juego de supervivencia y aventura en un mundo abierto de perspectiva en primera persona. El j… |

### 2. La misma consulta sin filtros y con filtros híbridos

Sin filtros:

```http
POST /search
{
  "consulta": "construir y gestionar una civilización a lo largo de la historia",
  "k": 5,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 189.9 ms

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Age of Empires II: The Age of Kings | jugabilidad | es | 0.828 | El jugador toma el control de una aldea o ciudad perteneciente a una determinada civilización y la guía a trav… |
| 2 | StarCraft II: Wings of Liberty | lore | es | 0.789 | Su personal estaba constituido por disidentes y gente descontenta que el gobierno consideraba prescindible. Lo… |
| 3 | Cyberpunk 2077 | desarrollo | es | 0.788 | El estilo kitsch fue contrarrestado por el neomilitarismo, un movimiento ascético donde el surgimiento de las … |
| 4 | Super Mario Odyssey | desarrollo | es | 0.784 | La abundancia de fósiles, que remiten a especies extintas, incluidos los dinosaurios, tiene como objetivo desp… |
| 5 | Civilization VI | resumen | en | 0.779 | Players do this by exploring the world, founding new cities, building city improvements, deploying military tr… |

Con filtros: solo juegos de estrategia, disponibles en Linux y lanzados desde 2010.

```http
POST /search
{
  "consulta": "construir y gestionar una civilización a lo largo de la historia",
  "k": 5,
  "plataformas": "Linux",
  "generos": "estrategia en tiempo real,videojuego de estrategia,videojuego de estrategia por turnos,4X",
  "fecha_desde": "2010-01-01",
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 148.1 ms

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Civilization VI | resumen | en | 0.779 | Players do this by exploring the world, founding new cities, building city improvements, deploying military tr… |
| 2 | Civilization VI | jugabilidad | es | 0.777 | La cultura obtenida de las ciudades se usa para avanzar en el árbol de principios de la misma manera. La cienc… |
| 3 | Civilization VI | jugabilidad | es | 0.768 | Estos definen aumentos o limitaciones para la civilización, como bonos de ataque mejorados para unidades milit… |
| 4 | Civilization VI | jugabilidad | es | 0.765 | A diferencia de su antecesor, regresa los líderes múltiples para algunas civilizaciones (siendo Grecia la únic… |
| 5 | Civilization VI | jugabilidad | es | 0.753 | Civilization VI incluye algunas mejoras además de las mecánicas comunes de la franquicia. Se basa en el modo d… |

Los filtros dejan fuera juegos anteriores a 2010 (Freeciv, The Battle for Wesnoth, Warzone 2100) y los que no son de estrategia o no están en Linux.

### 3. Búsqueda de texto completo (`modo=texto`)

Usa el índice `$text` sobre `documentos`: busca la palabra, no el significado.

```http
POST /search
{
  "consulta": "dragones",
  "modo": "texto",
  "k": 5
}
```

Latencia: 89.6 ms

| # | Juego | Documento | Tipo | Idioma | Score |
|---|---|---|---|---|---|
| 1 | Sekiro: Shadows Die Twice | Sekiro: Shadows Die Twice: Synopsis | lore | en | 1.020 |
| 2 | Sekiro: Shadows Die Twice | Sekiro: Shadows Die Twice: Trama | lore | es | 1.019 |
| 3 | Chrono Trigger | Chrono Trigger: Development | desarrollo | en | 0.940 |
| 4 | Chrono Trigger | Chrono Trigger: Desarrollo | desarrollo | es | 0.890 |
| 5 | Chrono Trigger | Chrono Trigger: Introducción | resumen | en | 0.887 |

<!-- /seccion -->

<!-- seccion:imagenes -->
## Búsqueda de imágenes con CLIP (`POST /search`, `modo=imagen`)

La colección `imagenes` tiene una portada o logo por juego (52), con su embedding CLIP de 512 dimensiones en el índice `vector_index_img`. CLIP pone textos e imágenes en el mismo espacio, así que la consulta puede ser un texto, una imagen o las dos. Las imágenes de consulta no están en la colección: son capturas y artes de Wikimedia Commons con licencia libre (ver [consultas_imagen/fuentes.md](consultas_imagen/fuentes.md)).

### 1. Texto → imagen

Se describe lo que se quiere ver, sin nombrar el juego.

```http
POST /search
{
  "modo": "imagen",
  "consulta": "underwater ocean diving",
  "k": 3,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 118.6 ms

| # | Imagen | Juego | Score |
|---|---|---|---|
| 1 | <img src="../../data/imagenes/subnautica_1.png" height="50"> | Subnautica | 0.638 |
| 2 | <img src="../../data/imagenes/doom_1.png" height="50"> | Doom | 0.620 |
| 3 | <img src="../../data/imagenes/undertale_1.png" height="50"> | Undertale | 0.606 |

```http
POST /search
{
  "modo": "imagen",
  "consulta": "red cowboy western",
  "k": 3,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 125.8 ms

| # | Imagen | Juego | Score |
|---|---|---|---|
| 1 | <img src="../../data/imagenes/red-dead-redemption-2_1.png" height="50"> | Red Dead Redemption 2 | 0.644 |
| 2 | <img src="../../data/imagenes/hedgewars_1.png" height="50"> | Hedgewars | 0.615 |
| 3 | <img src="../../data/imagenes/stardew-valley_1.png" height="50"> | Stardew Valley | 0.614 |

```http
POST /search
{
  "modo": "imagen",
  "consulta": "a penguin driving a kart",
  "k": 3,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Latencia: 118.0 ms

| # | Imagen | Juego | Score |
|---|---|---|---|
| 1 | <img src="../../data/imagenes/supertuxkart_1.png" height="50"> | SuperTuxKart | 0.618 |
| 2 | <img src="../../data/imagenes/chrono-trigger_1.png" height="50"> | Chrono Trigger | 0.605 |
| 3 | <img src="../../data/imagenes/portal-2_1.png" height="50"> | Portal 2 | 0.603 |

### 2. Imagen → imagen

Se sube una imagen y se buscan las más parecidas. La consulta nunca es idéntica a la imagen guardada: es otro logo, otra portada o una captura del juego.

| Imagen de consulta | Qué es | Top-1 | Score | Top-2 | Top-3 | ¿Acierta? |
|---|---|---|---|---|---|---|
| <img src="consultas_imagen/xonotic_2.png" height="70"> | Icono antiguo de Xonotic | **Xonotic** | 0.964 | Elite: Dangerous | Undertale | sí |
| <img src="consultas_imagen/kerbal-space-program_3.png" height="70"> | Portada del disco de la banda sonora de Kerbal Space Program | **Kerbal Space Program** | 0.779 | Stellaris | No Man's Sky | sí |
| <img src="consultas_imagen/luanti_2.jpg" height="70"> | Captura de Luanti (Minetest) | **Luanti** | 0.828 | Undertale | Minecraft | sí |
| <img src="consultas_imagen/warzone-2100_1.jpg" height="70"> | Pantalla principal de Warzone 2100 | **Warzone 2100** | 0.793 | Elite: Dangerous | Minecraft | sí |
| <img src="consultas_imagen/supertuxkart_1.png" height="70"> | Captura de una carrera en SuperTuxKart | Super Mario Odyssey | 0.811 | Hedgewars | Luanti | no |

En negrita el juego correcto. Los cuatro primeros encuentran su juego en el primer lugar. La captura de SuperTuxKart no: la base solo tiene el logo del juego, que no se parece a una carrera, y CLIP la acerca a la portada colorida de Super Mario Odyssey. Con una sola imagen por juego, una captura de gameplay solo acierta si se parece a la portada o al logo guardado.

### 3. Multimodal: imagen sola frente a imagen + texto

Con imagen y texto, la API suma los dos vectores CLIP normalizados y busca con el resultado. El texto corrige los casos en que la imagen sola falla.

| Imagen de consulta | Texto agregado | Solo imagen (top-3) | Imagen + texto (top-3) |
|---|---|---|---|
| <img src="consultas_imagen/celeste_2.png" height="70"> | pixel art mountain climbing platformer | Stellaris, **Celeste**, No Man's Sky | **Celeste**, No Man's Sky, Stardew Valley |
| <img src="consultas_imagen/supertuxkart_1.png" height="70"> | open source kart racing game with Tux the penguin | Super Mario Odyssey, Hedgewars, Luanti | Super Mario Odyssey, **SuperTuxKart**, Hedgewars |
| <img src="consultas_imagen/0-a-d_1.jpg" height="70"> | ancient civilizations real-time strategy | God of War, Mass Effect 2, Terraria | God of War, **0 A.D.**, Mass Effect 2 |

En negrita el juego correcto. Con la portada de Celeste, la imagen sola pone primero a Stellaris (otra portada con montañas y cielo) y el texto sube Celeste al primer lugar. En SuperTuxKart y 0 A.D. el juego correcto no estaba en el top-3 y con el texto entra al segundo lugar.

Ejemplo de la petición multimodal (`multipart/form-data`):

```bash
curl -X POST localhost:8000/search -F modo=imagen -F k=3 \
  -F "imagen=@docs/evidencia/consultas_imagen/celeste_2.png" \
  -F "consulta=pixel art mountain climbing platformer"
```

<!-- /seccion -->

<!-- seccion:rag -->
## RAG complejo (`POST /rag`)

La API recupera los k chunks más similares (con los filtros indicados), los numera como contexto y el LLM responde citando cada afirmación con `[n]`, donde n es la posición en `fuentes`.

### 1. Pregunta que combina varios juegos y filtros de plataforma, género y fecha

```http
POST /rag
{
  "pregunta": "¿Qué juegos de estrategia para Linux lanzados desde 2010 hay y en qué se diferencian sus mecánicas?",
  "k": 8,
  "plataformas": [
    "Linux"
  ],
  "generos": [
    "estrategia en tiempo real",
    "videojuego de estrategia",
    "videojuego de estrategia por turnos",
    "4X"
  ],
  "fecha_desde": "2010-01-01",
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Modelo: `openai/gpt-oss-120b` · estrategia: `sentence-aware` · latencia: 2693.9 ms

**Respuesta:**

> Los juegos de estrategia que aparecen en el contexto y que están disponibles para Linux y fueron lanzados a partir de 2010 son:
> 
> | Juego | Año de lanzamiento | Tipo de estrategia | Mecánicas principales que lo diferencian |
> |-------|-------------------|--------------------|------------------------------------------|
> | **FTL: Faster Than Light** | 2012 (versión original) | Roguelite / gestión táctica en tiempo real | El jugador controla una nave espacial y debe asignar energía a sistemas (escudos, armas, motores) mientras viaja por sectores generados proceduralmente. Cada partida es única y la muerte es permanente, lo que obliga a planificar recursos y rutas en cada encuentro. Su enfoque está en la gestión de sistemas y la toma de decisiones rápidas más que en la construcción de ejércitos o ciudades [1][5][6] |
> | **Civilization VI** | 2016 | 4X por turnos | El jugador dirige una civilización a lo largo de la historia, gestionando ciudades, investigación tecnológica, diplomacia y combate. Introduce mecánicas como los “momentos eureka” que aceleran la investigación al cumplir objetivos específicos, y el “Mayhem level” que hace que la IA actúe de forma más impredecible para mantener al jugador siempre ocupado [2][4] |
> | **0 A.D.** | 2010 (beta pública) – lanzamiento estable posterior | Estrategia en tiempo real (RTS) | Se basa en la construcción de bases, desarrollo económico, entrenamiento de unidades y investigación tecnológica, con una progresión de fases (aldea → pueblo → ciudad) que desbloquea nuevas unidades, edificios y tecnologías. Además, incluye unidades y edificios únicos para cada civilización y combate tanto terrestre como naval [8] |
> 
> **Diferencias de mecánicas**
> 
> 1. **Gestión vs. Construcción vs. Expansión**  
>    - *FTL* se centra en la gestión de sistemas de una única nave y en la supervivencia a corto plazo, con mapas generados aleatoriamente y permadeath.  
>    - *Civilization VI* se enfoca en la expansión a gran escala de una civilización a lo largo de siglos, combinando gestión de ciudades, investigación y diplomacia.  
>    - *0 A.D.* ofrece la clásica experiencia de RTS de construir bases, recolectar recursos y producir unidades para enfrentamientos en tiempo real.
> 
> 2. **Temporalidad del juego**  
>    - *FTL* es una experiencia de corta duración (una partida típica dura entre 30 min y 2 h).  
>    - *Civilization VI* y *0 A.D.* pueden extenderse durante varias horas o incluso decenas de partidas, con partidas que pueden durar de 30 min (micro‑juegos) hasta varias horas (partidas épicas).
> 
> 3. **Generación procedural vs. mapa estático**  
>    - *FTL* utiliza generación procedural de sectores y eventos, lo que garantiza una alta rejugabilidad.  
>    - *Civilization VI* y *0 A.D.* utilizan mapas predefinidos o generados al inicio de la partida, pero el desarrollo posterior depende de las decisiones del jugador y de la IA.
> 
> 4. **Muerte permanente vs. persistencia**  
>    - En *FTL* la muerte del capitán significa el fin de la partida (permadeath).  
>    - En *Civilization VI* y *0 A.D.* el jugador puede perder una partida pero volver a intentarla sin penalizaciones permanentes.
> 
> 5. **Elementos de IA dinámica**  
>    - *Civilization VI* incorpora el “Mayhem level”, que hace que la IA actúe de forma más errática para mantener la partida interesante [4].  
>    - *0 A.D.* y *FTL* no presentan este sistema de “mayhem”; su desafío proviene de la gestión de recursos y del azar (en *FTL*) o de la competencia directa entre jugadores/IA (en *0 A.D.*).
> 
> En resumen, aunque los tres títulos son juegos de estrategia disponibles para Linux y posteriores a 2010, sus mecánicas difieren notablemente: *FTL* es una experiencia de gestión táctica y roguelite con permadeath; *Civilization VI* es un 4X por turnos con expansión a gran escala y sistemas de IA dinámicos; y *0 A.D.* es un RTS tradicional centrado en la construcción de bases y combate en tiempo real.

**Fuentes recuperadas:**

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | FTL: Faster Than Light | resumen | en | 0.777 | The concept for FTL was based on tabletop board games and other non-strategic space combat… |
| 2 | Civilization VI | jugabilidad | es | 0.758 | Por ejemplo, una unidad guerrera se puede asignar a una unidad constructora para proteger … |
| 3 | Civilization VI | resena | en | 0.757 | By 2019, the game had sold 5.5 million units, and by 2023, the total sales of the game wer… |
| 4 | Civilization VI | desarrollo | en | 0.749 | Beach previously designed a system in the Civilization V: Brave New World expansion that g… |
| 5 | FTL: Faster Than Light | resena | en | 0.749 | The iPad version of FTL: Advanced Edition was praised for the intuitive touch controls, fi… |
| 6 | FTL: Faster Than Light | desarrollo | en | 0.749 | They agreed they would spend a year towards development and if their efforts did not pan o… |
| 7 | FTL: Faster Than Light | desarrollo | es | 0.749 | Acordaron que trabajarían en el desarrollo del juego durante un año y si sus esfuerzos no … |
| 8 | 0 A.D. | jugabilidad | en | 0.747 | 0 A.D. features the traditional real-time strategy gameplay components of building a base,… |

### 2. Comparación entre dos juegos

```http
POST /rag
{
  "pregunta": "Compara cómo se explora el mundo en Outer Wilds y en Subnautica",
  "k": 8,
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Modelo: `openai/gpt-oss-120b` · estrategia: `sentence-aware` · latencia: 731.7 ms

**Respuesta:**

> El contexto proporcionado solo contiene información sobre la exploración en *Outer Wilds* (por ejemplo, el jugador explora un sistema planetario en bucles temporales y utiliza caminata, salto y jetpack) [2]. No se incluye ningún detalle acerca de cómo se explora el mundo en *Subnautica*. Por lo tanto, no es posible comparar ambos juegos con la información disponible.

**Fuentes recuperadas:**

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Outer Wilds | resumen | en | 0.814 | Outer Wilds is a 2019 action-adventure game developed by Mobius Digital and published by A… |
| 2 | Outer Wilds | jugabilidad | en | 0.813 | Outer Wilds is an action-adventure game set in a small planetary system in which the playe… |
| 3 | Super Mario Odyssey | desarrollo | es | 0.812 | Dado que cada uno es un mundo abierto, los han llenado de pequeños detalles y elementos qu… |
| 4 | The Witcher 3: Wild Hunt | desarrollo | es | 0.799 | The Witcher 3: Wild Hunt presenta en la última saga de Geralt de Rivia un mundo inmensamen… |
| 5 | Super Mario Odyssey | desarrollo | es | 0.779 | La «intensidad» [del título] era el lema del equipo. Se propuso que los mundos abiertos no… |
| 6 | Outer Wilds | desarrollo | en | 0.779 | The Outer Wilds space program aesthetic follows a design of "camping in space", and combin… |
| 7 | Super Mario Odyssey | jugabilidad | es | 0.777 | Cada mundo se distingue por su temática y sus condiciones climáticas. Por ejemplo, el Rein… |
| 8 | Mass Effect 2 | lore | en | 0.774 | The body is pulled into the orbit of a nearby planet and recovered by Cerberus, who begins… |

**Limitación observada.** La pregunta se convierte en un solo vector, y ese vector quedó más cerca de los chunks de uno de los dos juegos, así que el otro no entró en el top-k. El modelo no inventó la parte que faltaba: dijo que el contexto no alcanzaba. Para preguntas comparativas habría que dividir la pregunta en una búsqueda por juego y unir los resultados antes de generar.

### 3. Pregunta en inglés con filtro de tipo de documento (reseñas)

```http
POST /rag
{
  "pregunta": "How did critics receive Hollow Knight and what did they praise?",
  "k": 5,
  "idioma": "en",
  "tipo": "resena",
  "usuario_id": "6b1738440eee517d2b0c7a73"
}
```

Modelo: `openai/gpt-oss-120b` · estrategia: `sentence-aware` · latencia: 778.4 ms

**Respuesta:**

> Critics received *Hollow Knight* very positively. The PC, PlayStation 4 and Xbox One versions earned “generally favorable” reviews and the Switch version even achieved “universal acclaim” on Metacritic, with 97 % of reviewers recommending the game on OpenCritic [1]. Reviewers highlighted its atmosphere, visuals, sound and music, as well as the “tight” and responsive combat and movement systems [1][4]. They also praised the charm system for offering a huge variety of upgrades with “no wrong choices” [2][4].

**Fuentes recuperadas:**

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Hollow Knight | resena | en | 0.823 | Hollow Knight's PC, PlayStation 4, and Xbox One versions received "generally favorable" re… |
| 2 | Hollow Knight | resena | en | 0.798 | There were no wrong choices." Adam Abou-Nasr from NintendoWorldReport stated: "Charms offe… |
| 3 | Hollow Knight | resena | en | 0.789 | Hollow Knight had sold over 500,000 copies by November 2017 and surpassed 1 million in sal… |
| 4 | Hollow Knight | resena | en | 0.786 | Critics recognised the combat system as simple and nuanced; they praised its responsivenes… |
| 5 | Hades | resena | en | 0.770 | Hades received "universal acclaim", according to review aggregator website Metacritic. Fel… |

<!-- /seccion -->

<!-- seccion:estrategias -->
## La misma consulta con las tres estrategias de chunking

Consulta de prueba **Q08**: *Juego para diseñar cohetes y poner naves en órbita con física realista* (juego esperado: Kerbal Space Program). Se ejecuta igual con cada estrategia; solo cambia `estrategia`, es decir, qué colección de chunks se consulta. Arriba los 3 primeros fragmentos recuperados, abajo la respuesta del RAG.

### fixed-size

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Stellaris | jugabilidad | es | 0.773 | Stellaris es un juego de gran estrategia en tiempo real ambientado en el espacio en el año 2200. Los jugadores controlan naves espaciales y los buques de investigación, entre otras cosas. El combate se centra más en la p… |
| 2 | Warzone 2100 | jugabilidad | es | 0.764 | El juego es totalmente 3D, mapeado sobre un grid; los vehículos se mueven por el mapa adecuándose a las irregularidades del terreno, y los proyectiles pueden ser bloqueados realisticamente por montículos y cerros. La cám… |
| 3 | Half-Life 2 | resumen | es | 0.761 | jugador que combina combate, exploración, resolución de acertijos, plataformas y secuencias guionizadas. El juego incorpora un sistema de física basado en Havok que permite interactuar con numerosos objetos del entorno d… |

**Respuesta del RAG:**

> El contexto proporcionado no menciona ningún juego que permita diseñar cohetes y colocar naves en órbita con física realista. Por lo tanto, no puedo responder a la pregunta con la información disponible.

### sentence-aware

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Kerbal Space Program | jugabilidad | es | 0.853 | El juego permite diseñar, construir y pilotar naves, como cohetes espaciales y aviones a partir de módulos prefabricados, también conocidos como partes. Estas partes incluyen los motores, tanques de combustible y las ala… |
| 2 | Stellaris | jugabilidad | es | 0.792 | Stellaris es un juego de gran estrategia en tiempo real ambientado en el espacio en el año 2200. Los jugadores controlan naves espaciales y los buques de investigación, entre otras cosas. El combate se centra más en la p… |
| 3 | Elite: Dangerous | jugabilidad | es | 0.772 | Se basa en la generación por procedimientos de acuerdo con los modelos científicos reales, de los cuales alrededor de 150 mil sistemas estelares se toman a partir de datos astronómicos del mundo real. El desarrollador de… |

**Respuesta del RAG:**

> El juego que permite diseñar cohetes y poner naves en órbita con una física realista es **Kerbal Space Program**[1].

### semantic

| # | Juego | Tipo | Idioma | Score | Fragmento |
|---|---|---|---|---|---|
| 1 | Kerbal Space Program | jugabilidad | es | 0.853 | El juego permite diseñar, construir y pilotar naves, como cohetes espaciales y aviones a partir de módulos prefabricados, también conocidos como partes. Estas partes incluyen los motores, tanques de combustible y las ala… |
| 2 | Stellaris | jugabilidad | es | 0.803 | Stellaris es un juego de gran estrategia en tiempo real ambientado en el espacio en el año 2200. Los jugadores controlan naves espaciales y los buques de investigación, entre otras cosas.… |
| 3 | Stellaris | resumen | es | 0.766 | Stellaris es un videojuego de gran estrategia 4X desarrollado y publicado por Paradox Interactive. El juego gira en torno a la exploración del espacio, la gestión de un imperio, la diplomacia y la guerra con otras civili… |

**Respuesta del RAG:**

> Kerbal Space Program es el juego que permite diseñar cohetes y otras naves a partir de piezas modulares y lanzarlas al espacio, ofreciendo una simulación de física orbital bastante realista[1].

### Resumen

| Estrategia | Juego top-1 | Score top-1 | ¿Kerbal en el top-5? | ¿El RAG responde? |
|---|---|---|---|---|
| fixed-size | Stellaris | 0.773 | no | no |
| sentence-aware | Kerbal Space Program | 0.853 | sí | sí |
| semantic | Kerbal Space Program | 0.853 | sí | sí |

El pasaje sobre diseñar cohetes existe en las tres colecciones y en todas abre el chunk. La diferencia es lo que viene después: en fixed-size el chunk se llena hasta 256 tokens y sigue con otros temas del artículo, mientras que en sentence-aware mide menos de la mitad y trata solo del diseño de naves. Como el embedding representa todo el chunk, el de fixed-size queda "diluido" y otros juegos espaciales lo superan; el chunk más enfocado sube al primer lugar (score 0.853) y el modelo puede responder.

<!-- /seccion -->

<!-- seccion:historial -->
## Historial del usuario (`GET /users/{id}/history`)

Cada búsqueda con `usuario_id` se agrega al historial de **Usuario Demo** con `$push` + `$slice: -20` (se guardan las últimas 20). Total actual: 20. Últimas 10:

```http
GET /users/6b1738440eee517d2b0c7a73/history
```

| Fecha (UTC) | Tipo | Estrategia | Consulta |
|---|---|---|---|
| 2026-12-09 00:30:22 | rag | semantic | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:30:18 | vectorial | semantic | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:30:16 | rag | sentence-aware | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:30:13 | vectorial | sentence-aware | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:30:11 | rag | fixed-size | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:30:07 | vectorial | fixed-size | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:29:36 | rag | semantic | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:29:33 | vectorial | semantic | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:29:30 | rag | sentence-aware | Juego para diseñar cohetes y poner naves en órbita con física realista |
| 2026-12-09 00:29:27 | vectorial | sentence-aware | Juego para diseñar cohetes y poner naves en órbita con física realista |

<!-- /seccion -->
