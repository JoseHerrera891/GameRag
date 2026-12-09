# Demo de la API de GameRAG

Salida real de `scripts/demo_api.py` contra la API local y MongoDB Atlas (última ejecución: 2026-12-08 19:19). Los fragmentos se recortan para leerlos.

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

<!-- seccion:historial -->
## Historial del usuario (`GET /users/{id}/history`)

Cada búsqueda con `usuario_id` se agrega al historial de **Usuario Demo** con `$push` + `$slice: -20` (se guardan las últimas 20). Total actual: 20. Últimas 10:

```http
GET /users/6b1738440eee517d2b0c7a73/history
```

| Fecha (UTC) | Tipo | Estrategia | Consulta |
|---|---|---|---|
| 2026-12-09 00:19:16 | rag | sentence-aware | How did critics receive Hollow Knight and what did they praise? |
| 2026-12-09 00:19:13 | rag | sentence-aware | Compara cómo se explora el mundo en Outer Wilds y en Subnautica |
| 2026-12-09 00:19:10 | rag | sentence-aware | ¿Qué juegos de estrategia para Linux lanzados desde 2010 hay y en qué se diferen |
| 2026-12-09 00:18:40 | rag | sentence-aware | How did critics receive Hollow Knight and what did they praise? |
| 2026-12-09 00:18:37 | rag | sentence-aware | Compara cómo se explora el mundo en Outer Wilds y en Subnautica |
| 2026-12-09 00:18:34 | rag | sentence-aware | ¿Qué juegos de estrategia para Linux lanzados desde 2010 hay y en qué se diferen |
| 2026-12-09 00:18:27 | vectorial | sentence-aware | construir y gestionar una civilización a lo largo de la historia |
| 2026-12-09 00:18:24 | vectorial | sentence-aware | construir y gestionar una civilización a lo largo de la historia |
| 2026-12-09 00:18:22 | vectorial | sentence-aware | juego de supervivencia explorando un océano en un planeta alienígena |
| 2026-12-08 23:56:00 | rag | sentence-aware | juego espacial de supervivencia |

<!-- /seccion -->
