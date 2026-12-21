---
titulo: "Un procesador cuántico gana el 98 % de las partidas de un juego que, sin cuántica, no pasa del 89 %"
fecha: 2026-11-19
publicada: 2026-12-21
resumen: "El equipo de Google Quantum AI usa el «cuadrado mágico» para medir la contextualidad, uno de los rasgos que más separan la mecánica cuántica del sentido común."
fuente: "Science"
revision: "revisado por pares"
etiquetas: [contextualidad, entrelazamiento, computación cuántica]
---
**Qué han hecho.** El juego consiste en rellenar una cuadrícula de 3 × 3 con +1 y −1, de modo que cada fila multiplicada dé +1 y cada columna dé −1. Es imposible: contando por filas, la cantidad de −1 sale par; contando por columnas, impar. En la versión para dos jugadores, una recibe una fila y otro una columna, las rellenan sin comunicarse y ganan si coinciden en la casilla donde se cruzan. Con cualquier estrategia clásica se gana, como mucho, en 8 de cada 9 rondas (el 88,9 %). Con cúbits entrelazados, el procesador Willow ganó el **98,30 %**.

**Qué significa.** No se puede pensar que cada casilla tenía ya un valor fijo, el mismo se mirase junto a su fila o junto a su columna: el resultado depende de con qué otras cosas se mide. A eso se le llama **contextualidad**. En otra prueba del mismo trabajo, la cantidad que la mide llegó a 5,59, cuando sin ella no puede pasar de 4 y la teoría permite hasta 6.

**Qué no dice.** No da la razón a ninguna interpretación: las principales predicen el mismo resultado. Los dos jugadores del experimento son cúbits de un mismo procesador, así que no es una prueba a distancia. Y el titular de «105 cúbits» se refiere a otra tarea del artículo, en la que la ventaja se compara con un límite clásico que los propios autores presentan como conjetura.

## Fuentes

- Google Quantum AI y colaboradores, «Quantum-classical separation in bounded-resource tasks arising from measurement contextuality», *Science* 394, 870–874 (2026). [doi:10.1126/science.aec3042](https://www.science.org/doi/10.1126/science.aec3042) · [versión abierta en arXiv](https://arxiv.org/abs/2512.02284)
- [Explicación del equipo en el blog de Google Research](https://research.google/blog/a-game-you-cannot-win-unless-you-have-a-quantum-computer/) (19 de noviembre de 2026; está escrita por los autores, no es una valoración independiente)
