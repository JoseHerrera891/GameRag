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
