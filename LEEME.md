# Les Pingarates · el blog de Muchos Mundos

Blog de divulgación sobre la mecánica cuántica, la interpretación de Everett y las preguntas filosóficas que abre.
Está hecho con el mismo generador y el mismo diseño que L'Allindiaor (proyecto IA WARNING), adaptado a la base de Muchos Mundos.
Dirección prevista: la de `url` en `sitio.yaml` (provisional hasta que se elija dominio).

## Cómo está hecho

Un sitio estático generado con Python (`construir.py`), sin dependencias raras: solo `markdown` y `pyyaml`.
Cada vez que se sube un cambio a la rama `main`, GitHub lo genera y lo publica solo
(`.github/workflows/publicar.yml`).

## Escribir una entrada

Crea un archivo `.md` en `contenido/articulos/` o `contenido/noticias/` con esta cabecera:

```
---
titulo: "Título de la entrada"
fecha: 2026-12-20
resumen: "Una o dos frases que salen en la portada."
categoria: Everett              # solo artículos
etiquetas: [everett, probabilidad]
icono: ramas                     # ramas, atomo, escudo, reloj, grafica, bombilla, trofeo, ojo, aviso, balanza, libro
color: azul                      # azul, oro, verde, violeta
destacado: true                  # opcional: el artículo grande de la portada
borrador: true                   # opcional: no se publica hasta quitarlo
publicada: 2026-12-20            # opcional: día en que sale en el blog si es distinto de «fecha» (manda en el orden de «Últimas noticias»)
---
Texto en Markdown...
```

Los enlaces a la base se escriben como en la base (`[estado relativo](#c-estado-relativo)`, `[capítulo](#g-everett)`, `[pregunta 2](#p-2)`) y llevan a la página de esa ficha en el blog;
las figuras, como `![Pie de figura](figuras/nombre.svg)`; las citas, `[@Autor 2024]`.

### Noticias

Van en `contenido/noticias/` con dos campos más: `fuente` (la revista o el repositorio) y `revision` («revisado por pares» o «prepublicación, sin revisar por pares»). `fecha` es la del trabajo y `publicada`, el día en que sale en el blog. Criterios: se parte del trabajo original y no de lo que cuenta la prensa, se enlaza siempre, y cada noticia tiene tres partes: «Qué han hecho», «Qué significa» y «Qué no dice».

## Traer cambios de la base de conocimiento

```
python herramientas/importar_base.py "G:\Mi unidad\EN MARCHA\MuchosMundos"
```

Genera `datos/base.json` (fichas, capítulos y preguntas, sin notas internas ni campos `falta`) y copia las figuras. El exportador va con el blog (`herramientas/exportar_base.py`) y usa `herramientas/comun.py` de la base, así que no hace falta tocar la carpeta de Muchos Mundos. Con eso `construir.py` crea las páginas de «La base»: libro, conceptos, preguntas abiertas con sus posturas, autores y fuentes (las secciones sin fichas, como incidentes o predicciones, no se generan). Nada más de la base se sube.

## Fórmulas

Las fórmulas de la base (`$…$` y `$$…$$`) se protegen antes de convertir el Markdown y se dibujan con MathJax 3, con las macros de `conocimiento/esquema/macros-latex.yaml` (`\ket`, `\braket`…). MathJax solo se carga en las páginas que tienen fórmulas.

## Portada

Además del destacado y los artículos, la portada muestra las partes del libro con sus capítulos y unas preguntas abiertas (`preguntas_portada` en `sitio.yaml`). «Empieza aquí», el texto de la caja de la base y las introducciones también se cambian en `sitio.yaml`.

## Filosofía

`/filosofia/` reúne los capítulos de la parte filosófica del libro (salen solos al importar la base) y los conceptos sueltos que se indiquen en `filosofia` de `sitio.yaml`, más las preguntas abiertas de ese tema.

## Ver el sitio en tu ordenador

```
pip install -r requisitos.txt
python construir.py --borradores
cd _sitio
python -m http.server 8000
```

y abre http://localhost:8000

## Entradas programadas

Una entrada con `fecha` futura no se publica hasta ese día: el sitio se reconstruye cada mañana (hacia las 5:17, hora peninsular, por el flujo de publicación) y la saca sola. El texto ya está en el repositorio público, así que quien mire el código puede leerlo antes.

## Buscadores

`construir.py` genera `sitemap.xml` y `robots.txt` y pone en cada página la URL canónica, la descripción y las etiquetas para compartir (la imagen es `estatico/compartir.png`). Los artículos y noticias llevan además datos estructurados de artículo. Para dar de alta el sitio en Google Search Console o Bing Webmaster Tools, pon el código de verificación que te den en `verificacion_google` o `verificacion_bing` de `sitio.yaml`.

## Novedades

La portada muestra las seis últimas noticias y «Noticias» está en el menú. La página /novedades/ (enlazada desde Noticias) mezcla las noticias (se añaden solas) con las novedades de la página que no son artículos: fichas o capítulos de la base actualizados, predicciones y secciones nuevas. Esas se escriben a mano en `datos/novedades.yaml` (fecha, tipo Base/Sección/Predicción, texto breve para el público y enlace). Después de cada cambio en la base, añade allí una línea.

El destacado de la portada es siempre el artículo más reciente (a igual fecha, el fijado); la presentación queda en «Empieza aquí».
