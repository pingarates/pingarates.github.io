#!/usr/bin/env python3
"""Genera el sitio estático del blog en _sitio/ (configuración en sitio.yaml).

Uso (desde la carpeta del blog):
    python construir.py            # genera _sitio/
    python construir.py --borradores   # incluye también las entradas con borrador: true

Lee:
    sitio.yaml                      configuración
    contenido/articulos/*.md        artículos (front matter YAML + Markdown)
    contenido/noticias/*.md         noticias cortas
    contenido/paginas/*.md          páginas sueltas (acerca.md…)
    datos/base.json                 la base de conocimiento, exportada con herramientas/importar_base.py
    base.py                         páginas del libro, conceptos y demás fichas
    estatico/                       se copia tal cual (CSS, JS, logo, figuras)
"""
import datetime as dt
import html
import json
import pathlib
import re
import shutil
import sys
import unicodedata

import markdown
import yaml

import base as _b
from base import Base, tarjeta_pred, panel_predicciones

RAIZ = pathlib.Path(__file__).resolve().parent
SALIDA = RAIZ / "_sitio"
BORRADORES = "--borradores" in sys.argv
HOY = dt.date.today()
import hashlib
# Versión de los estáticos: cambia cuando cambian, para que el navegador no use una copia vieja.
VERSION = hashlib.sha1(b"".join((pathlib.Path(__file__).resolve().parent / "estatico" / n).read_bytes() for n in ("estilo.css", "sitio.js"))).hexdigest()[:8]

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Iconos de trazo (viewBox 0 0 24 24) para las tarjetas.
ICONOS = {
    "escudo": "M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7z M9 12l2 2 4-4",
    "reloj": "M12 7v5l3 3 M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0",
    "grafica": "M3 20h18 M5 16l4-5 4 3 6-8",
    "bombilla": "M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3",
    "trofeo": "M8 21h8 M12 17v4 M7 4h10v5a5 5 0 0 1-10 0z M17 6h3v2a3 3 0 0 1-3 3 M7 6H4v2a3 3 0 0 0 3 3",
    "ojo": "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
    "aviso": "M12 3l9 16H3z M12 10v4 M12 17h.01",
    "balanza": "M12 3v18 M5 21h14 M4 8h16 M7 8l-3 6a3 3 0 0 0 6 0z M17 8l-3 6a3 3 0 0 0 6 0z",
    "libro": "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z M4 19V5",
    "ramas": "M12 22v-7 M12 15c0-4-6-4-7-9 M12 15c0-4 6-4 7-9 M8.5 10.5C7.5 8 8.5 5 9 3 M15.5 10.5c1-2.5 0-5.5-.5-7.5",
    "atomo": "M12 12h.01 M12 3c4.5 0 4.5 18 0 18S7.5 3 12 3 M4.2 7.5c2.2-3.9 17.8 5.1 15.6 9S2 11.4 4.2 7.5 M19.8 7.5c2.2 3.9-13.4 12.9-15.6 9S17.6 3.6 19.8 7.5",
}
COLORES = {"oro": "c-oro", "azul": "c-azul", "verde": "c-verde", "violeta": "c-violeta"}


# ---------------------------------------------------------------- utilidades

def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def esc(t):
    return html.escape(str(t), quote=True)


def fecha_larga(f):
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def fecha_corta(f):
    return f"{f.day} {MES_CORTO[f.month - 1]} {f.year}"


def leer_md(ruta):
    texto = ruta.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", texto, re.S)
    if not m:
        sys.exit(f"Falta el front matter (--- … ---) en {ruta}")
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)


def a_fecha(v, ruta):
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        sys.exit(f"Fecha no válida ({v!r}) en {ruta}: usa AAAA-MM-DD")


RESOLVER = None  # lo fija main() con la base cargada
CITAR = None


def preparar_md(texto):
    """Adapta el Markdown de la base: enlaces a fichas → páginas del blog, figuras, citas."""
    if RESOLVER:
        texto = re.sub(r"\]\(#([a-z]{1,3}-[^)\s]+)\)",
                       lambda m: f"]({RESOLVER(m.group(1)) or '#'})", texto)
    texto = re.sub(r"\]\((?:\.\./)*figuras/", "](/figuras/", texto)
    citar = CITAR or esc
    texto = re.sub(r"\[@([^\]]+)\]",
                   lambda m: '<span class="cita">(' + "; ".join(citar(c.strip().lstrip("@")) for c in m.group(1).split(";")) + ")</span>",
                   texto)
    return texto


MATES = re.compile(r"\$\$(.+?)\$\$|(?<![\\$\w])\$(?!\s)([^$\n]+?)(?<!\s)\$(?![\w$])", re.S)


def proteger_mates(texto):
    """Saca las fórmulas ($…$ y $$…$$) antes del Markdown para que no las estropee."""
    guardadas = []

    def guardar(m):
        if m.group(1) is not None:
            guardadas.append(f'<span class="math display">\\[{html.escape(m.group(1).strip(), quote=False)}\\]</span>')
        else:
            guardadas.append(f'<span class="math">\\({html.escape(m.group(2), quote=False)}\\)</span>')
        return f"\x00M{len(guardadas) - 1}\x00"

    # Fuera de los bloques de código
    trozos = re.split(r"(```.*?```|`[^`\n]*`)", texto, flags=re.S)
    texto = "".join(t if i % 2 else MATES.sub(guardar, t) for i, t in enumerate(trozos))
    return texto, guardadas


def md_a_html(texto):
    texto, mates = proteger_mates(texto)
    h = markdown.markdown(preparar_md(texto),
                          extensions=["tables", "fenced_code", "attr_list", "footnotes", "sane_lists"])
    # Imagen sola en un párrafo → figura con pie (el texto alternativo).
    h = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)"\s*/?></p>',
               r'<figure><img src="\2" alt="\1" loading="lazy"><figcaption>\1</figcaption></figure>', h)
    h = h.replace("<table>", '<div class="tabla"><table>').replace("</table>", "</table></div>")
    h = re.sub(r"<p>\x00M(\d+)\x00</p>", lambda m: mates[int(m.group(1))].replace('<span class="math display">', '<div class="math display">').replace("</span>", "</div>") if "display" in mates[int(m.group(1))] else m.group(0), h)
    return re.sub(r"\x00M(\d+)\x00", lambda m: mates[int(m.group(1))], h)


def texto_plano(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()


def minutos_lectura(texto):
    return max(1, round(len(texto.split()) / 220))


# ---------------------------------------------------------------- contenido

PROXIMAS = []  # entradas programadas (fecha futura): solo título y fecha, para «Próximamente»


def cargar_entradas(tipo):
    entradas = []
    for ruta in sorted((RAIZ / "contenido" / tipo).glob("*.md")):
        meta, cuerpo = leer_md(ruta)
        if meta.get("borrador") and not BORRADORES:
            continue
        for campo in ("titulo", "fecha"):
            if campo not in meta:
                sys.exit(f"Falta «{campo}» en {ruta}")
        e = dict(meta)
        e["tipo"] = tipo
        e["slug"] = meta.get("slug") or ruta.stem
        e["fecha"] = a_fecha(meta["fecha"], ruta)
        # «publicada»: día en que salió en el blog (si falta, la fecha de la entrada). Manda en el orden.
        e["publicada"] = a_fecha(meta["publicada"], ruta) if meta.get("publicada") else e["fecha"]
        if e["fecha"] > HOY and not BORRADORES:
            if not meta.get("borrador"):
                PROXIMAS.append({"titulo": meta["titulo"], "fecha": e["fecha"], "tipo": tipo})
            continue  # programada: sale sola el día de su fecha (el sitio se reconstruye cada mañana)
        e["etiquetas"] = meta.get("etiquetas") or []
        e["html"] = md_a_html(cuerpo)
        e["minutos"] = minutos_lectura(cuerpo)
        e["url"] = f"/{tipo}/{e['slug']}/"
        e.setdefault("resumen", "")
        e["color"] = COLORES.get(meta.get("color", "azul"), "c-azul")
        e["icono"] = ICONOS.get(meta.get("icono", "libro"), ICONOS["libro"])
        entradas.append(e)
    entradas.sort(key=lambda e: (e["publicada"], e["fecha"]), reverse=True)
    return entradas


def cargar_datos(nombre):
    ruta = RAIZ / "datos" / f"{nombre}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []


# ---------------------------------------------------------------- plantillas

CFG = yaml.safe_load((RAIZ / "sitio.yaml").read_text(encoding="utf-8"))
_b.INTRO_CONCEPTOS = CFG.get("intro_conceptos", _b.INTRO_CONCEPTOS)
_b.INTRO_BASE = CFG.get("intro_base", _b.INTRO_BASE)
_b.FILOSOFIA = CFG.get("filosofia")

LOGO = ('<svg class="logo" width="40" height="40" viewBox="0 0 48 48" aria-hidden="true">'
        '<path class="logo-pingarata" d="M13 8.16 C13.84 9.84, 15.4 11.28, 15.4 12.6 A2.4 2.4 0 0 1 10.6 12.6 C10.6 11.28, 12.16 9.84, 13 8.16 Z"/><path class="logo-pingarata" d="M20 16.56 C21.19 18.94, 23.4 20.98, 23.4 22.85 A3.4 3.4 0 0 1 16.6 22.85 C16.6 20.98, 18.81 18.94, 20 16.56 Z"/><path class="logo-gota" d="M29 21.36 C30.89 25.14, 34.4 28.38, 34.4 31.35 A5.4 5.4 0 0 1 23.6 31.35 C23.6 28.38, 27.11 25.14, 29 21.36 Z"/><ellipse class="logo-anillo" opacity="1" cx="29" cy="42" rx="4" ry="1.3"/><ellipse class="logo-anillo" opacity="0.6" cx="29" cy="42" rx="9" ry="2.8"/><ellipse class="logo-anillo" opacity="0.3" cx="29" cy="42" rx="14.5" ry="4.5"/></svg>')

ICONO_BUSCAR = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>')
ICONO_LUNA = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
              'stroke-width="2" aria-hidden="true"><path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/></svg>')


ESTADISTICAS = (f'<script data-goatcounter="{esc(CFG["goatcounter"])}" async src="https://gc.zgo.at/count.js"></script>'
                if CFG.get("goatcounter") else "")
VERIFICACION = "".join(f'\n<meta name="{n}" content="{esc(CFG[k])}">' for k, n in
                       (("verificacion_google", "google-site-verification"), ("verificacion_bing", "msvalidate.01"))
                       if CFG.get(k))


def pagina(titulo, cuerpo, activa="/", descripcion=None, con_lateral=True, lateral=""):
    titulo_doc = CFG.get("titulo_portada", CFG["titulo"]) if titulo is None else f"{titulo} · {CFG['titulo']}"
    menu = "".join(
        f'<a class="nav{" activa" if m["url"] == activa else ""}" href="{m["url"]}"'
        f'{" aria-current=\"page\"" if m["url"] == activa else ""}>{esc(m["nombre"])}</a>'
        for m in CFG["menu"])
    principal = (f'<div class="contenedor rejilla"><main id="contenido" class="principal">{cuerpo}</main>'
                 f'<aside class="lateral" aria-label="Barra lateral">{lateral}</aside></div>'
                 if con_lateral else f'<main id="contenido" class="contenedor solo">{cuerpo}</main>')
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo_doc)}</title>
<meta name="description" content="{esc(descripcion or CFG['descripcion'])}">
<link rel="icon" href="/logo.svg" type="image/svg+xml">{VERIFICACION}
<link rel="alternate" type="application/rss+xml" title="{esc(CFG['titulo'])}" href="/feed.xml">
<link rel="stylesheet" href="/estilo.css?v={VERSION}">
<script>try{{var t=localStorage.getItem('tema');if(t)document.documentElement.dataset.tema=t}}catch(e){{}}</script>
<script src="/sitio.js?v={VERSION}" defer></script>
{ESTADISTICAS}
</head>
<body>
<a class="saltar" href="#contenido">Saltar al contenido</a>
<header class="cabecera"><div class="contenedor cabecera-fila">
<a class="marca" href="/">{LOGO}<span><span class="marca-fila"><span class="marca-nombre">{esc(CFG['titulo'])}</span><span class="marca-origen">{esc(CFG.get('origen', ''))}</span></span><span class="marca-lema">{esc(CFG['lema'])}</span></span></a>
<nav class="menu" aria-label="Secciones">{menu}</nav>
<div class="botones"><a class="boton-icono" href="/buscar/" aria-label="Buscar">{ICONO_BUSCAR}</a>
<button class="boton-icono" id="cambiar-tema" type="button" aria-label="Cambiar entre modo claro y oscuro">{ICONO_LUNA}</button></div>
</div></header>
{principal}
<footer class="pie"><div class="contenedor pie-fila">
<span>{esc(CFG['titulo'])} · {esc(CFG['descripcion'])}</span>
<span>{esc(CFG.get('origen', ''))}{' · ' if CFG.get('origen') else ''}<a href="/feed.xml">RSS</a> · Contenido bajo licencia {esc(CFG['licencia'])}</span>
</div></footer>
</body>
</html>
"""


def tarjeta(e):
    return f"""<a class="tarjeta" href="{e['url']}">
<div class="tarjeta-imagen {e['color']}"><svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{e['icono']}"/></svg></div>
<div class="tarjeta-cuerpo">{'<span class="fijado">Fijado</span>' if e.get('fijado') else ''}<span class="categoria {e['color']}">{esc(e.get('categoria', 'Artículo'))}</span>
<h3>{esc(e['titulo'])}</h3><p>{esc(e['resumen'])}</p><span class="meta">{fecha_corta(e['fecha'])}</span></div></a>"""


def fila_noticia(n):
    etiqueta = n["etiquetas"][0] if n["etiquetas"] else ""
    # Noticias: la fecha del hallazgo (no la de publicación en el blog) y de dónde sale.
    f = n["fecha"] if n["tipo"] == "noticias" else n["publicada"]
    anio = f" {f.year}" if f.year != HOY.year else ""
    origen = " · ".join(esc(n[k]) for k in ("fuente", "revision") if n.get(k))
    return (f'<a class="noticia" href="{n["url"]}"><span class="noticia-fecha">{f.day} {MES_CORTO[f.month - 1]}{anio}</span>'
            f'<span class="noticia-texto">{esc(n["titulo"])}'
            + (f'<span class="noticia-origen">{origen}</span>' if origen else "") + "</span>"
            + (f'<span class="etiqueta">{esc(etiqueta)}</span>' if etiqueta else "") + "</a>")


def cargar_novedades(noticias):
    """Une noticias y novedades de la página (datos/novedades.yaml), de más reciente a más antigua."""
    items = [{"fecha": n["publicada"], "tipo": "Noticia", "texto": n["titulo"], "url": n["url"]} for n in noticias]
    ruta = RAIZ / "datos" / "novedades.yaml"
    if ruta.exists():
        for x in yaml.safe_load(ruta.read_text(encoding="utf-8")) or []:
            f = x["fecha"] if isinstance(x["fecha"], dt.date) else dt.date.fromisoformat(str(x["fecha"]))
            if f <= HOY:
                items.append({"fecha": f, "tipo": x.get("tipo", "Base"), "texto": x["texto"], "url": x["enlace"]})
    orden = {"Noticia": 0, "Sección": 1, "Predicción": 2, "Base": 3}
    return sorted(items, key=lambda i: (-i["fecha"].toordinal(), orden.get(i["tipo"], 9)))


def fila_novedad(i):
    return (f'<a class="noticia" href="{i["url"]}"><span class="noticia-fecha">{i["fecha"].day} {MES_CORTO[i["fecha"].month - 1]}</span>'
            f'<span class="noticia-texto">{esc(i["texto"])}</span>'
            f'<span class="etiqueta tipo-{slug(i["tipo"])}">{esc(i["tipo"])}</span></a>')


DIAS_SEMANA = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
EMPIEZA_AQUI = [(x["texto"], x["url"]) for x in CFG.get("empieza_aqui", [])]


def lateral(entradas, etiquetas, meses, novedades=()):
    nubes = "".join(f'<a class="etiqueta" href="/etiquetas/{slug(t)}/">{esc(t)}</a>'
                    for t, _ in sorted(etiquetas.items(), key=lambda x: (-len(x[1]), x[0]))[:14])
    archivo = "".join(f'<a href="/archivo/#{k}"><span>{esc(nombre)}</span><span class="tenue">{n}</span></a>'
                      for k, nombre, n in meses[:6])
    prox = sorted({p["titulo"]: p for p in PROXIMAS}.values(), key=lambda p: p["fecha"])[:4]
    bloque_prox = ("" if not prox else '<section class="bloque"><h2 class="titulo-lateral">Próximamente</h2><div class="proximas">'
                   + "".join(f'<div class="proxima"><span class="proxima-fecha">{DIAS_SEMANA[p["fecha"].weekday()]} {p["fecha"].day} {MES_CORTO[p["fecha"].month - 1]}</span>'
                             f'<span>{esc(p["titulo"])}</span></div>' for p in prox)
                   + '<a class="mas" href="/feed.xml">Avísame cuando salgan (RSS) →</a></div></section>')
    empieza = "".join(f'<a href="{u}">{esc(t)}</a>' for t, u in EMPIEZA_AQUI)
    bloque_nov = ("" if not novedades else '<section class="bloque caja novedades-lateral"><h2 class="titulo-lateral">Novedades</h2><div class="novedades-mini">'
                  + "".join(f'<a href="{i["url"]}"><span class="novedad-meta">{i["fecha"].day} {MES_CORTO[i["fecha"].month - 1]} · {esc(i["tipo"])}</span>'
                            f'<span>{esc(i["texto"])}</span></a>' for i in novedades[:6])
                  + '</div><a class="mas" href="/novedades/">Todas las novedades →</a></section>')
    return f"""{bloque_nov}{bloque_prox}<section class="bloque"><h2 class="titulo-lateral">Empieza aquí</h2><div class="recientes">{empieza}</div></section>
<section class="bloque caja" id="calendario" aria-label="Calendario de entradas"><noscript>Activa JavaScript para ver el calendario.</noscript></section>
<section class="bloque"><h2 class="titulo-lateral">Etiquetas</h2><div class="nube">{nubes}</div><a class="mas" href="/etiquetas/">Todas las etiquetas →</a></section>
<section class="bloque"><h2 class="titulo-lateral">Archivo</h2><div class="archivo-lista">{archivo}</div></section>
<section class="bloque caja"><h2 class="titulo-serif">La base de conocimiento</h2><p class="texto-caja">{esc(CFG.get('texto_base', ''))}</p><a class="boton oro" href="/investigacion/">Entrar en la base →</a></section>
<section class="bloque caja suave"><h2 class="titulo-serif">Sigue a {esc(CFG['titulo'])}</h2><p>Recibe cada entrada nueva en tu lector de noticias. El boletín por correo llegará pronto.</p><a class="boton" href="/feed.xml">Suscribirse por RSS</a></section>"""


def cabecera_seccion(titulo, ver_url=None, ver_texto="Ver todos →", nivel="h2"):
    ver = f'<a class="ver" href="{ver_url}">{ver_texto}</a>' if ver_url else ""
    return f'<div class="cab-seccion"><{nivel} class="titulo-seccion">{esc(titulo)}</{nivel}>{ver}</div>'


# ---------------------------------------------------------------- construcción

PAGINAS = {}  # ruta del sitemap -> fecha de última modificación (o None)
NO_INDEXAR = {"404.html", "buscar/index.html"}


def seo(ruta_rel, contenido):
    """Añade URL canónica, etiquetas para compartir (Open Graph y Twitter) y registra la página para el sitemap."""
    base = CFG["url"].rstrip("/")
    ruta = "/" + ruta_rel.removesuffix("index.html")
    url = base + ruta
    t = re.search(r"<title>(.*?)</title>", contenido, re.S)
    d = re.search(r'<meta name="description" content="(.*?)">', contenido, re.S)
    titulo, desc = (t.group(1) if t else CFG["titulo"]), (d.group(1) if d else "")
    if d and ruta != "/" and html.unescape(desc) == CFG["descripcion"]:
        # Sin descripción propia: se toma el primer párrafo con texto de la página.
        m = re.search(r'<main[^>]*>(.*?)</main>', contenido, re.S)
        for par in re.findall(r"<p[^>]*>(.*?)</p>", m.group(1) if m else "", re.S):
            texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", par))).strip()
            if len(texto) > 60:
                desc = esc(texto)
                break
        else:
            desc = esc(f"{html.unescape(titulo).split(' · ')[0]}, en {CFG['titulo']}: {CFG['descripcion'][0].lower()}{CFG['descripcion'][1:]}")
    plano = html.unescape(desc)
    if len(plano) > 160:
        plano = plano[:157].rsplit(" ", 1)[0].rstrip(",;:.") + "…"
    desc = esc(plano)
    if d:
        contenido = contenido.replace(d.group(0), f'<meta name="description" content="{desc}">', 1)
    es_entrada = re.fullmatch(r"/(articulos|noticias)/[^/]+/", ruta) is not None
    extra = [f'<link rel="canonical" href="{url}">',
             '<meta property="og:site_name" content="' + esc(CFG["titulo"]) + '">',
             '<meta property="og:locale" content="es_ES">',
             f'<meta property="og:type" content="{"article" if es_entrada else "website"}">',
             f'<meta property="og:url" content="{url}">',
             f'<meta property="og:title" content="{titulo}">',
             f'<meta property="og:description" content="{desc}">',
             f'<meta property="og:image" content="{base}/compartir.png">',
             '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
             '<meta name="twitter:card" content="summary_large_image">']
    if ruta_rel in NO_INDEXAR:
        extra = ['<meta name="robots" content="noindex">']
    else:
        PAGINAS.setdefault(url, None)
    return contenido.replace("</head>", "\n".join(extra) + "\n</head>", 1)


HUELLAS = {}  # URL -> huella del contenido principal, para avisar a IndexNow solo de lo que cambia


def script_mates():
    """MathJax con las macros de la base (\\ket, \\braket…), solo en las páginas con fórmulas."""
    macros = {}
    ruta = RAIZ / "datos" / "base.json"
    if ruta.exists():
        for k, v in (json.loads(ruta.read_text(encoding="utf-8")).get("macros") or {}).items():
            macros[k] = [v["def"], v["args"]] if v.get("args") else v["def"]
    conf = {"tex": {"inlineMath": [["\\(", "\\)"]], "displayMath": [["\\[", "\\]"]], "macros": macros},
            "options": {"processHtmlClass": "math", "ignoreHtmlClass": "prosa|entrada|principal|lateral|cabecera|pie"},
            "svg": {"fontCache": "global"}}
    return ("<script>window.MathJax=" + json.dumps(conf) + "</script>\n"
            '<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-svg.js"></script>\n')


MATHJAX = None


def escribir(ruta_rel, contenido):
    global MATHJAX
    if ruta_rel.endswith(".html") and 'class="math' in contenido:
        MATHJAX = MATHJAX or script_mates()
        contenido = contenido.replace("</head>", MATHJAX + "</head>", 1)
    if ruta_rel.endswith(".html") and "</head>" in contenido:
        contenido = seo(ruta_rel, contenido)
        if ruta_rel not in NO_INDEXAR and "<main" in contenido:
            principal = contenido[contenido.index("<main"):contenido.find("</main>") + 7]
            url = CFG["url"].rstrip("/") + "/" + ruta_rel.removesuffix("index.html")
            HUELLAS[url] = hashlib.sha1(principal.encode()).hexdigest()[:12]
    destino = SALIDA / ruta_rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")


def main():
    articulos = cargar_entradas("articulos")
    noticias = cargar_entradas("noticias")
    paginas = {p.stem: leer_md(p) for p in (RAIZ / "contenido" / "paginas").glob("*.md")}
    global RESOLVER, CITAR
    base = Base(RAIZ / "datos" / "base.json", md_a_html)
    _b.SEG = _b.seguimiento(RAIZ)
    if base.ok:
        RESOLVER = base.resolver_hash
        CITAR = base.cita_fuente
    articulos = cargar_entradas("articulos")  # otra vez, ya con los enlaces resueltos
    noticias = cargar_entradas("noticias")
    predicciones = base.tipos("prediccion") if base.ok else []
    todas = sorted(articulos + noticias, key=lambda e: (e["publicada"], e["fecha"]), reverse=True)

    etiquetas = {}
    for e in todas:
        for t in e["etiquetas"]:
            etiquetas.setdefault(t, []).append(e)
    meses = {}
    for e in todas:
        meses.setdefault(e["fecha"].strftime("%Y-%m"), []).append(e)
    lista_meses = [(k, f"{MESES[int(k[5:]) - 1].capitalize()} {k[:4]}", len(v))
                   for k, v in sorted(meses.items(), reverse=True)]
    # En la barra lateral, solo lo nuevo de la página: las noticias ya tienen su sección (Jose, 21-12).
    orden_lat = {"Sección": 0, "Predicción": 1, "Base": 2}
    nov_lat = sorted((i for i in cargar_novedades([]) if i["tipo"] != "Noticia"),
                     key=lambda i: (-i["fecha"].toordinal(), orden_lat.get(i["tipo"], 9)))
    lat = lateral(todas, etiquetas, lista_meses, nov_lat)

    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    shutil.copytree(RAIZ / "estatico", SALIDA)

    # Portada
    # Destacado: el artículo más reciente (la presentación no, que está en «Empieza aquí»); a igual fecha, el fijado.
    candidatos = [a for a in articulos if a["slug"] != "bienvenida"] or articulos
    destacado = next((a for a in candidatos if a.get("destacado")), None) or (
        max(candidatos, key=lambda a: (a["fecha"], bool(a.get("fijado")))) if candidatos else None)
    partes = []
    if destacado:
        figura = (LOGO.replace('width="40" height="40"', 'width="140" height="140"') + f'<span class="hecho-en">{esc(CFG.get("origen", ""))}</span>' if destacado.get("imagen") == "/logo.svg" else
                  f'<img src="{esc(destacado["imagen"])}" alt="">' if destacado.get("imagen") else
                  f'<svg width="120" height="120" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" aria-hidden="true"><path d="{destacado["icono"]}"/></svg>')
        partes.append(f"""<a class="destacado" href="{destacado['url']}">
<div class="destacado-imagen {destacado['color']}">{figura}</div>
<div class="destacado-texto"><div class="sobretitulo"><span class="marca-destacado">Destacado</span>{(' · ' + esc(destacado.get('categoria'))) if destacado.get('categoria') else ''}</div>
<h1 class="titulo-destacado">{esc(destacado['titulo'])}</h1><p>{esc(destacado['resumen'])}</p>
<div class="meta">Por {esc(CFG['autor'])} · {fecha_corta(destacado['fecha'])} · {destacado['minutos']} min de lectura</div></div></a>""")
    if noticias:
        partes.append('<section aria-labelledby="h-noticias">'
                      + cabecera_seccion("Últimas noticias", "/noticias/", "Todas las noticias →").replace('class="titulo-seccion"', 'class="titulo-seccion" id="h-noticias"')
                      + '<div class="lista-noticias">' + "".join(fila_noticia(n) for n in noticias[:6]) + "</div></section>")
    resto = [a for a in articulos if a is not destacado]
    resto = ([a for a in resto if a.get("fijado")] + [a for a in resto if not a.get("fijado")])[:6]  # fijados siempre primero
    if resto:
        partes.append("<section>" + cabecera_seccion("Artículos recientes", "/articulos/")
                      + '<div class="tarjetas">' + "".join(tarjeta(a) for a in resto) + "</div></section>")
    pend = sorted([p for p in predicciones if p.get("situacion", "pendiente") == "pendiente"],
                  key=lambda p: str(p.get("horizonte") or "9999"))[:3]
    if predicciones:
        partes.append('<section class="seccion-pred">' + cabecera_seccion("Predicciones en seguimiento", "/predicciones/", "Ver todas →")
                      + panel_predicciones(base, predicciones, sin_cumplidas=True) + "</section>")
        partes.insert((1 if destacado else 0) + bool(noticias), partes.pop())  # debajo de las noticias
    if base.ok:  # el libro y las preguntas abiertas, para quien llega por primera vez
        partes.append('<section>' + cabecera_seccion("El libro", "/libro/", "Ver el índice →") + base.resumen_libro() + "</section>")
        partes.append('<section>' + cabecera_seccion("Preguntas abiertas", "/preguntas/", "Ver las " + str(len(base.d["preguntas"])) + " →")
                      + base.resumen_preguntas(CFG.get("preguntas_portada") or []) + "</section>")
    escribir("index.html", pagina(None, "".join(partes), "/", lateral=lat))

    # Entradas individuales
    for e in todas:
        etq = "".join(f'<a class="etiqueta" href="/etiquetas/{slug(t)}/">{esc(t)}</a>' for t in e["etiquetas"])
        seccion = "Artículos" if e["tipo"] == "articulos" else "Noticias"
        origen = " · ".join(esc(e[k]) for k in ("fuente", "revision") if e.get(k))
        origen = f'<p class="origen-noticia"><strong>De dónde sale:</strong> {origen}</p>' if origen else ""
        sale = (f' · publicada aquí el {fecha_larga(e["publicada"])}' if e["publicada"] != e["fecha"] else "")
        cuerpo = f"""<article class="entrada">
<nav class="miga" aria-label="Ruta"><a href="/{e['tipo']}/">{seccion}</a>{(' · ' + esc(e['categoria'])) if e.get('categoria') else ''}</nav>
<h1 class="titulo-entrada">{esc(e['titulo'])}</h1>
{f'<p class="entradilla">{esc(e["resumen"])}</p>' if e['resumen'] else ''}
<div class="meta">Por {esc(CFG['autor'])} · <time datetime="{e['fecha'].isoformat()}">{fecha_larga(e['fecha'])}</time>{sale} · {e['minutos']} min de lectura</div>
{origen}<div class="prosa">{e['html']}</div>
<div class="nube pie-entrada">{etq}</div></article>"""
        url_e = CFG["url"].rstrip("/") + e["url"]
        ld = {"@context": "https://schema.org", "@type": "NewsArticle" if e["tipo"] == "noticias" else "Article",
              "headline": e["titulo"], "description": e["resumen"], "datePublished": e["publicada"].isoformat(),
              "dateModified": e["publicada"].isoformat(), "inLanguage": "es", "mainEntityOfPage": url_e,
              "image": CFG["url"].rstrip("/") + "/compartir.png",
              "author": {"@type": "Organization", "name": CFG["autor"], "url": CFG["url"]},
              "publisher": {"@type": "Organization", "name": CFG["titulo"],
                            "logo": {"@type": "ImageObject", "url": CFG["url"].rstrip("/") + "/compartir.png"}},
              "keywords": ", ".join(e["etiquetas"])}
        html_e = pagina(e["titulo"], cuerpo, f"/{e['tipo']}/", e["resumen"], lateral=lat)
        html_e = html_e.replace("</head>", '<script type="application/ld+json">'
                                + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n</head>", 1)
        escribir(f"{e['tipo']}/{e['slug']}/index.html", html_e)
        PAGINAS[url_e] = e["publicada"].isoformat()

    # Listados
    escribir("articulos/index.html", pagina("Artículos",
             cabecera_seccion("Artículos", nivel="h1") + '<div class="tarjetas">' + "".join(tarjeta(a) for a in articulos) + "</div>",
             "/articulos/", lateral=lat))
    escribir("novedades/index.html", pagina("Novedades",
             cabecera_seccion("Novedades", "/noticias/", "Solo noticias →", nivel="h1")
             + '<p class="leyenda">Todo lo nuevo en ' + esc(CFG["titulo"]).replace("'", "&#39;") + ' que no es un artículo: noticias, fichas y capítulos actualizados de la base, predicciones y secciones nuevas.</p>'
             + '<div class="lista-noticias">' + "".join(fila_novedad(i) for i in cargar_novedades(noticias)) + "</div>",
             "/novedades/", lateral=lat))
    escribir("noticias/index.html", pagina("Noticias",
             cabecera_seccion("Noticias", "/novedades/", "Novedades de la página →", nivel="h1") + f'<p class="leyenda">{esc(CFG.get("intro_noticias", ""))}</p>' + '<div class="lista-noticias">' + "".join(fila_noticia(n) for n in noticias) + "</div>",
             "/noticias/", lateral=lat))

    indice_base = base.construir(escribir, pagina, cabecera_seccion, lat) if base.ok else []

    # Etiquetas y archivo
    for t, es in etiquetas.items():
        escribir(f"etiquetas/{slug(t)}/index.html", pagina(f"Etiqueta: {t}",
                 cabecera_seccion(f"Etiqueta: {t}", "/etiquetas/", "Todas las etiquetas →", nivel="h1")
                 + '<div class="lista-noticias">' + "".join(fila_noticia(e) for e in es) + "</div>", "", lateral=lat))
    escribir("etiquetas/index.html", pagina("Etiquetas",
             cabecera_seccion("Etiquetas", nivel="h1") + '<div class="nube grande">'
             + "".join(f'<a class="etiqueta" href="/etiquetas/{slug(t)}/">{esc(t)} <span class="tenue">{len(es)}</span></a>'
                       for t, es in sorted(etiquetas.items())) + "</div>", "", lateral=lat))
    arch = "".join(f'<section id="{k}"><h2 class="titulo-seccion">{esc(nombre)}</h2><div class="lista-noticias">'
                   + "".join(fila_noticia(e) for e in meses[k]) + "</div></section>" for k, nombre, _ in lista_meses)
    escribir("archivo/index.html", pagina("Archivo", cabecera_seccion("Archivo", nivel="h1") + arch, "", lateral=lat))

    # Páginas sueltas
    for nombre, (meta, cuerpo) in paginas.items():
        escribir(f"{nombre}/index.html", pagina(meta.get("titulo", nombre),
                 f'<article class="entrada"><h1 class="titulo-entrada">{esc(meta.get("titulo", nombre))}</h1><div class="prosa">{md_a_html(cuerpo)}</div></article>',
                 f"/{nombre}/", meta.get("resumen"), lateral=lat))

    # Buscador
    escribir("buscar/index.html", pagina("Buscar", """<h1 class="titulo-seccion">Buscar</h1>
<label class="etiqueta-campo" for="q">Qué buscas</label><input id="q" class="campo" type="search" autocomplete="off" placeholder="Por ejemplo: decoherencia">
<div id="resultados" class="lista-noticias" aria-live="polite"></div>""", "", lateral=lat))
    indice = [{"t": e["titulo"], "u": e["url"], "r": e["resumen"], "f": fecha_corta(e["fecha"]),
               "e": e["etiquetas"], "x": texto_plano(e["html"])[:3000]} for e in todas]
    indice += indice_base
    escribir("indice-busqueda.json", json.dumps(indice, ensure_ascii=False))
    escribir("entradas.json", json.dumps([{"f": e["fecha"].isoformat(), "t": e["titulo"], "u": e["url"]} for e in todas], ensure_ascii=False))

    # RSS
    items = "".join(f"""<item><title>{esc(e['titulo'])}</title><link>{CFG['url']}{e['url']}</link><guid>{CFG['url']}{e['url']}</guid>
<pubDate>{dt.datetime.combine(e['publicada'], dt.time(8)).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate><description>{esc(e['resumen'])}</description></item>""" for e in todas[:30])
    escribir("feed.xml", f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel><title>{esc(CFG['titulo'])}</title><link>{CFG['url']}/</link>
<description>{esc(CFG['descripcion'])}</description><language>es</language>{items}</channel></rss>
""")
    escribir("404.html", pagina("Página no encontrada", '<h1 class="titulo-seccion">Esta página no existe</h1><p>Vuelve a la <a href="/">portada</a> o usa el <a href="/buscar/">buscador</a>.</p>', "", lateral=lat))

    hoy = HOY.isoformat()
    # Solo se pone lastmod cuando la fecha es real (la portada cambia a diario); si no, se omite,
    # porque Google deja de fiarse de un sitemap que marca todo como cambiado hoy.
    PAGINAS[CFG["url"].rstrip("/") + "/"] = hoy
    filas = "".join(f"<url><loc>{esc(u)}</loc>" + (f"<lastmod>{f}</lastmod>" if f else "") + "</url>\n"
                    for u, f in sorted(PAGINAS.items()))
    escribir("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + filas + "</urlset>\n")
    (SALIDA / "huellas.json").write_text(json.dumps(HUELLAS, sort_keys=True, indent=0), encoding="utf-8")
    escribir("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {CFG['url'].rstrip('/')}/sitemap.xml\n")
    print(f"{len(PAGINAS)} páginas en el sitemap.")
    print(f"Correcto. {len(articulos)} artículos, {len(noticias)} noticias, {len(indice_base)} páginas de la base → {SALIDA.relative_to(RAIZ)}/")


if __name__ == "__main__":
    main()
