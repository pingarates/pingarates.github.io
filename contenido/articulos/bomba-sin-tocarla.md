---
titulo: "La bomba que se detecta sin tocarla"
fecha: 2026-12-21
resumen: "Una bomba estalla con un solo fotón. La mecánica cuántica permite saber que está ahí sin que estalle, y el truco se ha comprobado en el laboratorio."
categoria: Experimentos
etiquetas: [superposición, interferencia, medida, interpretaciones]
icono: ojo
color: violeta
---
Una fábrica produce bombas tan sensibles que estallan en cuanto reciben un fotón, la cantidad más pequeña de luz que existe. Algunas han salido defectuosas: la luz las atraviesa y no pasa nada. Hay que separar las buenas de las malas, y mirarlas no sirve, porque mirar es iluminar. ¿Se puede encontrar una bomba buena sin hacerla estallar?

Con la física de la vida diaria, no. Con la mecánica cuántica, sí. Lo propusieron en 1993 los físicos Avshalom Elitzur y Lev Vaidman, y dos años después se probó en un laboratorio, con un objeto que absorbe la luz en el papel de la bomba.

## Un fotón y dos caminos

El aparato es sencillo. Un espejo que refleja la mitad de la luz y deja pasar la otra mitad (en el dibujo de más abajo, el «divisor») abre dos caminos. Más adelante, un segundo espejo igual los vuelve a juntar, y a la salida esperan dos detectores, C y D.

Los fotones se envían de uno en uno. Si se pone un detector en cada camino, cada fotón aparece entero en uno de los dos, nunca medio en cada uno. Lo natural es pensar que ha elegido un camino al azar. En ese caso, el segundo espejo volvería a repartir, y la mitad de los fotones acabaría en C y la otra mitad en D.

Pero no es lo que ocurre. Con los dos caminos libres y las distancias bien ajustadas, **todos los fotones llegan a C y ninguno a D**.

La teoría lo explica así: mientras nadie comprueba por dónde va, el fotón está en una **superposición** de los dos caminos y viaja como una onda. Las dos partes de la onda se refuerzan hacia C y se anulan hacia D. Es lo mismo que hacen unos auriculares con cancelación de ruido, que suman al ruido de fuera una onda opuesta y dejan silencio. La comparación tiene un límite: en los auriculares hay dos sonidos, y aquí un único fotón se anula consigo mismo.

## Ponemos la bomba

Colocamos ahora una bomba en el camino de abajo.

![Izquierda: con los dos caminos libres, el fotón sale siempre por C. Derecha: con una bomba buena en el camino de abajo, a veces suena D.](figuras/bomba-elitzur-vaidman.svg)

Si es defectuosa, la luz la atraviesa y todo sigue igual: siempre suena C. Si es buena, funciona como un detector, y al fotón ya no le queda más remedio que aparecer en un camino o en el otro. De cada 1000 fotones, de media:

| Qué ocurre | Fotones |
|---|---|
| La bomba estalla | 500 |
| Suena C, y no aprendemos nada | 250 |
| Suena D, y la bomba sigue intacta | 250 |

La última fila es la importante. Sin una bomba buena, D no suena nunca. Si suena D, **la bomba está ahí y funciona**. Y no ha estallado, así que, en la historia que vemos, el fotón no llegó a ella.

La bomba no empuja al fotón hacia D. Lo que hace es estropear la cancelación que mantenía D en silencio, como si alguien desconectara la onda opuesta de los auriculares.

## De una de cada tres a casi todas

Cuando suena C se puede probar con otro fotón. Aun así, con este método solo se salva una de cada tres bombas buenas; las otras dos estallan.

Se puede hacer mucho mejor. La idea es que el fotón dé muchas vueltas y que en cada una solo una parte muy pequeña de su onda se acerque a la bomba. En cada vuelta, el riesgo de explosión es mínimo, y la presencia de la bomba va dejando su huella. Según los cálculos, con 10 vueltas se detecta sin estallar el 78 % de las veces, y con 100, más del 97 %. Es una aplicación del **efecto Zenón cuántico**: un sistema vigilado muy a menudo apenas puede cambiar. En la ficha de [la bomba de Elitzur-Vaidman](#c-bomba-elitzur-vaidman) están las cuentas completas.

## Esto se ha hecho

- **En 1995**, el equipo de Paul Kwiat y Anton Zeilinger hizo una primera demostración con fotones sueltos.
- **En 1999**, con el método de las muchas vueltas, llegaron a una eficiencia de hasta el 73 %, frente al 33 % del método sencillo.
- **En 2021**, otro equipo lo consiguió con electrones dentro de un microscopio electrónico, con una eficiencia del 14 %. Interesa porque los electrones dañan las muestras delicadas, y verlas tocándolas menos sería una gran ventaja.

## Entonces, ¿qué ha pasado ahí dentro?

Los números no los discute nadie. Lo que se discute es la historia que hay detrás: ¿cómo trae el fotón noticias de un lugar por el que no ha pasado?

- **Para los muchos mundos de Everett**, el fotón sí tocó la bomba, pero en otra rama de la realidad, en la que estalló. Vaidman, uno de los autores de la idea, defiende esta lectura.
- **Para la [mecánica de Bohm](#c-bohm)**, el fotón fue siempre por el camino de arriba, pero lo guía una onda que recorre los dos. La onda que pasó por abajo se encontró con la bomba, y eso cambió el final.
- **Para la tradición de Copenhague**, la pregunta está mal hecha: la teoría dice qué detector sonará y con qué probabilidad, no qué hacía el fotón mientras nadie lo medía.

Las tres predicen los mismos resultados, así que este experimento no puede decidir entre ellas. Pero deja a la vista algo muy extraño: nadie ha visto estallar la bomba y, aun así, **que pudiera estallar ha cambiado lo que vemos**.

Para seguir tirando del hilo, el siguiente paso es [el problema de la medida](#g-partida).

## Fuentes

- A. C. Elitzur y L. Vaidman, «Quantum mechanical interaction-free measurements», *Foundations of Physics* 23 (1993). [arXiv:hep-th/9305002](https://arxiv.org/abs/hep-th/9305002)
- P. Kwiat y otros, «Interaction-free measurement», *Physical Review Letters* 74, 4763 (1995). [Ficha](https://experts.illinois.edu/en/publications/interaction-free-measurement/)
- P. G. Kwiat y otros, «High-efficiency quantum interrogation measurements via the quantum Zeno effect», *Physical Review Letters* 83, 4725 (1999). [arXiv:quant-ph/9909083](https://arxiv.org/abs/quant-ph/9909083)
- A. E. Turner y otros, «Interaction-free measurement with electrons», *Physical Review Letters* 127, 110401 (2021). [doi:10.1103/PhysRevLett.127.110401](https://doi.org/10.1103/PhysRevLett.127.110401)
- L. Vaidman, «Many-Worlds Interpretation of Quantum Mechanics», *Stanford Encyclopedia of Philosophy*. [Texto](https://plato.stanford.edu/entries/qm-manyworlds/)
