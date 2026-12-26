"""Páginas de la base de conocimiento dentro del blog.

Lee datos/base.json (lo genera herramientas/importar_base.py a partir de la base) y escribe:
  /libro/                      índice del libro y una página por capítulo
  /conceptos/                  índice A–Z y una página por concepto
  /investigacion/              portada de la investigación
  /incidentes/ /experimentos/ /predicciones/ /normas/ /preguntas/ /argumentos/
  /autores/ /organizaciones/ /fuentes/
Cada ficha tiene su propia dirección, con sus relaciones, fuentes y referencias.
"""
import html
import json
import re

# Dirección de cada tipo de entidad en el blog.
CARPETA = {
    "concepto": "conceptos", "incidente": "incidentes", "experimento": "experimentos",
    "prediccion": "predicciones", "norma": "normas", "pregunta": "preguntas", "argumento": "argumentos",
    "autor": "autores", "organizacion": "organizaciones", "fuente": "fuentes", "ecuacion": "ecuaciones",
}
NOMBRE_TIPO = {
    "concepto": "Concepto", "incidente": "Incidente", "experimento": "Experimento", "prediccion": "Predicción",
    "norma": "Norma", "pregunta": "Pregunta abierta", "argumento": "Argumento", "autor": "Autor",
    "organizacion": "Organización", "fuente": "Fuente", "tesis": "Postura", "ecuacion": "Ecuación",
}
# Prefijos de los enlaces internos de la base (#c-id, #i-id…).
PREFIJOS = {"c-": "concepto", "l-": "concepto", "d-": "concepto", "t-": "tesis", "ar-": "argumento",
            "ex-": "experimento", "i-": "incidente", "x-": "prediccion", "n-": "norma", "o-": "organizacion",
            "e-": "ecuacion", "a-": "autor"}
RELACION = {"tiene-miembro": "Miembros", "miembro-de": "Miembro de", "depende-de": "Depende de",
            "necesario-para": "Necesario para", "implica-a": "Implica a", "implicada-en": "Implicada en",
            "propuesto-por": "Propuesto por", "defendida-por": "Defendida por", "responde-a": "Responde a",
            "respondida-por": "Respondida por", "tratada-en": "Tratado en", "equivale-a": "Equivale a",
            "alternativa-a": "Alternativa a"}
INTRO_BASE = "Todo lo que sabemos, ordenado y enlazado, con sus fuentes."
INTRO_CONCEPTOS = "ideas clave, cada una con su explicación y sus fuentes."  # lo cambia construir.py con sitio.yaml
FILOSOFIA = None  # sección /filosofia/: la pone construir.py con sitio.yaml
INTERNO = [re.compile(r"\s*Web que sigue Jose\.")]  # notas de trabajo que no se publican


def esc(t):
    return html.escape(str(t), quote=True)


def limpiar(t):
    t = str(t or "")
    for r in INTERNO:
        t = r.sub("", t)
    return t.replace("Este visor reúne", "Este libro reúne").replace("este visor", "este libro")


class Base:
    def __init__(self, ruta, md_a_html):
        self.ok = ruta.exists()
        if not self.ok:
            return
        self.d = json.loads(ruta.read_text(encoding="utf-8"))
        self.E = self.d["entidades"]
        self.md = md_a_html
        self.por_n = {e["n"]: e["id"] for e in self.E.values() if e["tipo"] == "fuente"}
        self.preg_n = {e["n"]: e["id"] for e in self.E.values() if e["tipo"] == "pregunta"}
        self.etapas = self.d["guia"]["etapas"]
        self.etapa_de = {c: et["id"] for et in self.etapas for c in et["conceptos"]}
        self.temas = {t["id"]: t["nombre"] for t in (self.d.get("temas") or [])}

    # -------------------------------------------------------------- nombres y enlaces
    def tipos(self, t):
        return [e for e in self.E.values() if e["tipo"] == t]

    def url(self, eid):
        x = self.E.get(eid)
        if not x:
            return None
        if x["tipo"] == "tesis":
            return f"/preguntas/{x['pregunta']}/#{eid}" if x.get("pregunta") else None
        return f"/{CARPETA[x['tipo']]}/{eid}/"

    def nombre(self, eid):
        x = self.E.get(eid, {})
        if x.get("tipo") == "pregunta":
            return f"P{x['n']} · {x['pregunta']}"
        if x.get("tipo") == "autor":
            return x.get("nombre_completo") or x.get("nombre")
        if x.get("tipo") == "tesis":
            return f"{x.get('quien', '')}: {x.get('enunciado', '')}"
        return x.get("nombre") or x.get("corto") or x.get("enunciado") or eid

    def enlace(self, eid, corto=None):
        u = self.url(eid)
        n = esc(corto or self.nombre(eid))
        return f'<a href="{u}">{n}</a>' if u else n

    def resolver_hash(self, h):
        """#c-id, #p-3, #g-etapa… → dirección del blog (o None)."""
        if re.fullmatch(r"p-\d+", h):
            pid = self.preg_n.get(int(h[2:]))
            return f"/preguntas/{pid}/" if pid else None
        if h.startswith("g-"):
            return f"/libro/{h[2:]}/"
        if h.startswith("sec-"):
            return {"sec-incidentes": "/incidentes/", "sec-experimentos": "/experimentos/",
                    "sec-predicciones": "/predicciones/", "sec-normas": "/normas/", "sec-preguntas": "/preguntas/",
                    "sec-fuentes": "/fuentes/"}.get(h)
        for p, t in PREFIJOS.items():
            if h.startswith(p) and self.E.get(h[len(p):], {}).get("tipo") == t:
                return self.url(h[len(p):])
        if h in self.E:
            return self.url(h)
        return None

    # -------------------------------------------------------------- texto
    def texto(self, md):
        """Markdown de la base → HTML del blog, con citas numeradas. Devuelve (html, referencias)."""
        refs = []

        def cita(m):
            numeros = []
            for parte in m.group(1).split(";"):
                parte = parte.strip().lstrip("@").strip()
                if not parte:
                    continue
                mm = re.match(r"(\d\d)\b,?\s*(.*)", parte)
                if mm and mm.group(1) in self.por_n:
                    fid = self.por_n[mm.group(1)]
                    item = ("f", fid, mm.group(2))
                else:
                    item = ("t", parte, "")
                if item not in refs:
                    refs.append(item)
                k = refs.index(item) + 1
                numeros.append(f'<a href="#ref-{k}" class="ref">{k}</a>')
            return '<sup class="cit">' + ",".join(numeros) + "</sup>"

        md = re.sub(r"\[@([^\]\n]+)\]", cita, limpiar(md))

        def enlace(m):
            destino = self.resolver_hash(m.group(2))
            return f"[{m.group(1)}]({destino})" if destino else m.group(1)

        md = re.sub(r"\[([^\]]+)\]\(#([^)\s]+)\)", enlace, md)
        return self.md(md), refs

    def lista_referencias(self, refs):
        if not refs:
            return ""
        items = []
        for k, (clase, valor, extra) in enumerate(refs, 1):
            if clase == "f":
                txt = self.cita_obra(valor, extra)
            else:
                txt = esc(valor)
            items.append(f'<li id="ref-{k}">{txt}</li>')
        return '<section class="referencias"><h2>Referencias</h2><ol>' + "".join(items) + "</ol></section>"

    def obra(self, ref):
        """Referencia de un trabajo, con su enlace a arXiv o al DOI."""
        t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", esc(ref))
        t = re.sub(r"arXiv:([a-z-]+/\d{7}|\d{4}\.\d{4,5})", r'<a href="https://arxiv.org/abs/\1">arXiv:\1</a>', t)
        return re.sub(r"doi:(10\.[^\s,;)]+)", r'<a href="https://doi.org/\1">doi:\1</a>', t)

    def cita_obra(self, fid, extra):
        """Cita de una fuente. Si reúne varios trabajos, «L §3» se cambia por el trabajo L."""
        textos = self.E[fid].get("textos") or {}
        letra = r"(?<![\w§.])([A-Z]\w*)(?!\w)"
        if extra and any(l in textos for l in re.findall(letra, extra)):
            trozos = [t.strip() for t in re.split(r"\sy\s(?=[A-Z])", extra)]
            return "; ".join(re.sub(letra, lambda m: self.obra(textos[m.group(1)]) + ("," if m.end() < len(t) else "")
                                    if m.group(1) in textos else m.group(0), esc(t), count=1) for t in trozos)
        return self.enlace(fid, self.E[fid].get("corto")) + (f", {esc(extra)}" if extra else "")

    def cita_fuente(self, cita):
        m = re.match(r"(\d\d)\b,?\s*(.*)", str(cita))
        if m and m.group(1) in self.por_n:
            fid = self.por_n[m.group(1)]
            return self.cita_obra(fid, m.group(2))
        return esc(cita)

    # -------------------------------------------------------------- piezas de ficha
    def insignias(self, x):
        voc = self.d["vocabulario"]
        out = []
        if x.get("evidencia") in voc.get("evidencia", {}):
            out.append(f'<span class="ev ev-{x["evidencia"]}" title="{esc(voc["evidencia"][x["evidencia"]])}">'
                       f'{ {"empirica": "Empírica", "teorica": "Teórica", "especulativa": "Especulativa"}[x["evidencia"]] }</span>')
        if x.get("estado") in voc.get("estados", {}):
            out.append(f'<span class="etiqueta" title="{esc(voc["estados"][x["estado"]])}">{esc(x["estado"].capitalize())}</span>')
        if x.get("tema") in self.temas:
            out.append(f'<span class="etiqueta">{esc(self.temas[x["tema"]])}</span>')
        return '<div class="insignias">' + "".join(out) + "</div>" if out else ""

    def relaciones(self, x):
        grupos = {}
        for r in x.get("relaciones") or []:
            if r["a"] in self.E:
                grupos.setdefault(RELACION.get(r["tipo"], r["tipo"].replace("-", " ").capitalize()), []).append((r["a"], r.get("nota")))
        for r in x.get("entrantes") or []:
            if r["de"] in self.E and not (x["tipo"] == "pregunta" and self.E[r["de"]]["tipo"] == "tesis"):
                t = r.get("inversa") or r["tipo"]
                grupos.setdefault(RELACION.get(t, t.replace("-", " ").capitalize()), []).append((r["de"], r.get("nota")))
        if not grupos:
            return ""
        bloques = []
        for nombre, lista in grupos.items():
            vistos, items = set(), []
            for eid, nota in lista:
                if eid in vistos:
                    continue
                vistos.add(eid)
                tipo = NOMBRE_TIPO.get(self.E[eid]["tipo"], "")
                items.append(f'<li>{self.enlace(eid)} <span class="tenue">· {tipo}</span>'
                             + (f'<span class="nota-rel">{esc(nota)}</span>' if nota else "") + "</li>")
            bloques.append(f'<div class="grupo-rel"><h3>{esc(nombre)}</h3><ul>{"".join(items)}</ul></div>')
        return '<section class="relaciones"><h2>Relacionado</h2>' + "".join(bloques) + "</section>"

    def fuentes_de(self, x):
        items = []
        for f in x.get("fuentes") or []:
            if f.get("f") in self.E:
                items.append(f'<li>{self.enlace(f["f"], self.E[f["f"]].get("corto"))}{", " + esc(f["sec"]) if f.get("sec") else ""}</li>')
        for r in x.get("refs") or []:
            items.append(f"<li>{esc(r)}</li>")
        return ('<section class="referencias"><h2>Fuentes</h2><ul>' + "".join(items) + "</ul></section>") if items else ""

    # -------------------------------------------------------------- portada del blog
    def resumen_libro(self):
        """Las partes del libro con sus capítulos, numerados seguidos."""
        guia, n, html_ = self.d["guia"], 0, ""
        partes = guia.get("partes") or [{"titulo": "", "intro": "", "etapas": [e["id"] for e in self.etapas]}]
        for p in partes:
            ids = p.get("etapas") or [e["id"] for e in self.etapas if e.get("parte") == p.get("id")]
            caps = ""
            for et in (e for e in self.etapas if e["id"] in ids):
                n += 1
                caps += f'<a href="/libro/{et["id"]}/"><span class="tenue">{n}.</span> {esc(et["titulo"])}</a>'
            titulo = p.get("titulo", "")
            corto = titulo.split(" · ", 1)
            html_ += (f'<div class="parte-libro"><span class="parte-num">{esc(corto[0]) if len(corto) > 1 else ""}</span>'
                      f'<h3>{esc(corto[-1])}</h3><p>{esc(limpiar(p.get("intro", "")).split(". ")[0].rstrip(".") + ".")}</p>'
                      f'<div class="caps">{caps}</div></div>')
        return f'<div class="partes-libro">{html_}</div>'

    def grandes(self, nivel="h2"):
        """Tarjetas de las grandes preguntas (conocimiento/libro/grandes-preguntas.yaml)."""
        return '<div class="grandes">' + "".join(
            f'<a class="gran-pregunta" href="/filosofia/{g["id"]}/"><{nivel}>{esc(g["pregunta"])}</{nivel}><span>{esc(g["gancho"])}</span></a>'
            for g in self.d.get("grandes") or []) + "</div>"

    def resumen_preguntas(self, numeros):
        ps = ([p for n in numeros for p in self.d["preguntas"] if self.E[p["id"]]["n"] == n]
              or sorted(self.d["preguntas"], key=lambda p: -len(p["posiciones"])))[:4]
        out = ""
        for p in ps:
            x = self.E[p["id"]]
            quien = ", ".join(dict.fromkeys(self.E[t].get("quien", "") for t in p["posiciones"] if self.E[t].get("quien")))
            out += (f'<a class="pregunta-portada" href="{self.url(p["id"])}"><span class="pregunta-n">P{x["n"]}</span>'
                    f'<p>{esc(x["pregunta"])}</p><span class="meta">{len(p["posiciones"])} postura{"s" if len(p["posiciones"]) != 1 else ""}'
                    + (f' · {esc(quien[:90])}{"…" if len(quien) > 90 else ""}' if quien else "") + "</span></a>")
        return f'<div class="preguntas-portada">{out}</div>'

    # -------------------------------------------------------------- páginas
    def construir(self, escribir, pagina, cabecera_seccion, lat):
        if not self.ok:
            return []
        _escribir = escribir

        def escribir(ruta, contenido):  # no se crean listados de secciones vacías
            carpeta = ruta.split("/")[0]
            if ruta.endswith("/index.html") and ruta.count("/") == 1 and carpeta in VACIAS:
                return
            _escribir(ruta, contenido)
        VACIAS = {c for t, c in CARPETA.items() if not self.tipos(t)} - {"organizaciones"}
        indice = []

        def ficha(x, cuerpo_extra="", miga=None):
            eid = x["id"]
            cuerpo, refs = self.texto(x.get("texto", ""))
            titulo = x.get("titulo") or self.nombre(eid)
            tipo = NOMBRE_TIPO.get(x["tipo"], "")
            carpeta = CARPETA.get(x["tipo"], "")
            nombre_carpeta = {"conceptos": "Conceptos"}.get(carpeta, carpeta.capitalize())
            resumen = limpiar(x.get("resumen") or x.get("nota") or "")
            extra_cap = ""
            if x["tipo"] == "concepto" and eid in self.etapa_de:
                et = next(e for e in self.etapas if e["id"] == self.etapa_de[eid])
                extra_cap = f'<p class="en-capitulo">Se explica en el capítulo <a href="/libro/{et["id"]}/">{esc(et["titulo"])}</a>.</p>'
            html_ = f"""<article class="entrada ficha">
<nav class="miga" aria-label="Ruta"><a href="/{carpeta}/">{esc(miga or nombre_carpeta)}</a></nav>
<h1 class="titulo-entrada">{esc(titulo)}</h1>
{f'<p class="entradilla">{esc(resumen)}</p>' if resumen else ''}
{self.insignias(x)}{extra_cap}{cuerpo_extra}
<div class="prosa">{cuerpo}</div>
{self.lista_referencias(refs)}{self.relaciones(x)}{self.fuentes_de(x)}</article>"""
            escribir(f"{carpeta}/{eid}/index.html", pagina(titulo, html_, "", resumen, lateral=lat))
            indice.append({"t": titulo, "u": self.url(eid), "r": resumen, "f": tipo, "e": [tipo.lower()],
                           "x": re.sub(r"<[^>]+>", " ", cuerpo)[:2000]})

        def lista(carpeta, titulo, intro, filas):
            escribir(f"{carpeta}/index.html", pagina(titulo,
                     cabecera_seccion(titulo, nivel="h1") + (f'<p class="intro">{intro}</p>' if intro else "")
                     + '<div class="lista-noticias">' + "".join(filas) + "</div>", f"/{carpeta}/", lateral=lat))

        def fila(eid, izquierda, texto, sub=""):
            return (f'<a class="noticia" href="{self.url(eid)}"><span class="noticia-fecha">{esc(izquierda)}</span>'
                    f'<span class="noticia-texto"><strong>{esc(texto)}</strong>'
                    + (f'<span class="tenue bloque-texto">{esc(sub)}</span>' if sub else "") + "</span></a>")

        # ---- Libro
        caps = self.d["capitulos"]
        con_texto = [et for et in self.etapas if et["id"] in caps]
        for i, et in enumerate(con_texto):
            cuerpo, refs = self.texto(caps[et["id"]]["texto"])
            conceptos = "".join(
                f'<a class="tarjeta-concepto" href="/conceptos/{c}/"><strong>{esc(self.E[c].get("nombre", c))}</strong>'
                f'<span>{esc(self.E[c].get("resumen", ""))}</span></a>' for c in et["conceptos"] if c in self.E)
            ant = con_texto[i - 1] if i else None
            sig = con_texto[i + 1] if i + 1 < len(con_texto) else None
            nav = ('<nav class="pasos" aria-label="Capítulos">'
                   + (f'<a href="/libro/{ant["id"]}/">← {esc(ant["titulo"])}</a>' if ant else "<span></span>")
                   + (f'<a href="/libro/{sig["id"]}/">{esc(sig["titulo"])} →</a>' if sig else "<span></span>") + "</nav>")
            parte = next((p["titulo"] for p in self.d["guia"]["partes"] if p["id"] == et.get("parte")), "")
            html_ = f"""<article class="entrada">
<nav class="miga" aria-label="Ruta"><a href="/libro/">El libro</a> · {esc(parte)}</nav>
<h1 class="titulo-entrada">{i + 1}. {esc(caps[et['id']].get('titulo') or et['titulo'])}</h1>
<p class="entradilla">{esc(et.get('descripcion', ''))}</p>
<div class="prosa">{cuerpo}</div>
{self.lista_referencias(refs)}
<section class="relaciones"><h2>Conceptos de este capítulo</h2><div class="conceptos-cap">{conceptos}</div></section>
{nav}</article>"""
            escribir(f"libro/{et['id']}/index.html", pagina(et["titulo"], html_, "/libro/", et.get("descripcion"), lateral=lat))
            indice.append({"t": et["titulo"], "u": f"/libro/{et['id']}/", "r": et.get("descripcion", ""), "f": "Capítulo",
                           "e": ["libro"], "x": re.sub(r"<[^>]+>", " ", cuerpo)[:3000]})
        partes_html = ""
        n = 0
        for p in self.d["guia"]["partes"]:
            filas = ""
            for et in self.etapas:
                if et.get("parte") != p["id"] or et["id"] not in caps:
                    continue
                n += 1
                filas += (f'<a class="noticia" href="/libro/{et["id"]}/"><span class="noticia-fecha">{n}</span>'
                          f'<span class="noticia-texto"><strong>{esc(et["titulo"])}</strong>'
                          f'<span class="tenue bloque-texto">{esc(et.get("descripcion", ""))}</span></span></a>')
            if filas:
                partes_html += (f'<section><h2 class="titulo-seccion">{esc(p["titulo"])}</h2>'
                                f'<p class="intro">{esc(p.get("intro", ""))}</p><div class="lista-noticias">{filas}</div></section>')
        escribir("libro/index.html", pagina("El libro", cabecera_seccion("El libro", nivel="h1")
                 + f'<p class="intro grande-intro">{esc(limpiar(self.d["guia"].get("intro", "")))}</p>'
                 + f'<p><a class="boton" href="/libro/{con_texto[0]["id"]}/">Empezar por el capítulo 1 →</a></p>'
                 + partes_html, "/libro/", lateral=lat))

        # ---- Conceptos
        conceptos = sorted(self.tipos("concepto"), key=lambda e: e["nombre"].lower())
        for x in conceptos:
            ficha(x)
        letras, bloques = [], ""
        for x in conceptos:
            l = x["nombre"][0].upper().replace("Á", "A").replace("É", "E").replace("Í", "I").replace("Ó", "O").replace("Ú", "U")
            if l not in letras:
                if letras:
                    bloques += "</div></section>"
                letras.append(l)
                bloques += f'<section id="letra-{l}"><h2 class="titulo-seccion">{l}</h2><div class="lista-noticias">'
            bloques += fila(x["id"], "", x["nombre"], x.get("resumen", ""))
        bloques += "</div></section>"
        abc = '<nav class="abecedario" aria-label="Letras">' + "".join(f'<a href="#letra-{l}">{l}</a>' for l in letras) + "</nav>"
        escribir("conceptos/index.html", pagina("Conceptos", cabecera_seccion("Conceptos", nivel="h1")
                 + f'<p class="intro">{len(conceptos)} {esc(INTRO_CONCEPTOS)}</p>'
                 + abc + bloques, "/conceptos/", lateral=lat))

        # ---- Incidentes, experimentos, predicciones, normas, argumentos
        inc = sorted(self.tipos("incidente"), key=lambda e: str(e.get("fecha", "")), reverse=True)
        for x in inc:
            ficha(x, f'<p class="meta">{esc(x.get("sistema", ""))} · {esc(texto_fecha(x.get("fecha")))}</p>')
        lista("incidentes", "Incidentes",
              "Casos reales en los que un sistema de IA causó, o estuvo a punto de causar, daños, contados con lo que está verificado.",
              [fila(x["id"], texto_fecha(x.get("fecha")), x["nombre"], x.get("resumen", "")) for x in inc])

        exp = sorted(self.tipos("experimento"), key=lambda e: e.get("anio", 0), reverse=True)
        for x in exp:
            extra = (f'<p class="meta">{esc(x.get("grupo", ""))} · {x.get("anio", "")}</p>'
                     + (f'<div class="destacado-resultado"><strong>Resultado.</strong> {esc(x["resultado"])}</div>' if x.get("resultado") else "")
                     + (f'<p><a href="{esc(x["url"])}">Leer el artículo original ↗</a></p>' if x.get("url") else ""))
            ficha(x, extra)
        lista("experimentos", "Experimentos",
              "Los experimentos publicados que sostienen lo que sabemos de cómo se comportan los sistemas de IA.",
              [fila(x["id"], str(x.get("anio", "")), x["nombre"], x.get("resumen", "")) for x in exp])

        pre = sorted(self.tipos("prediccion"), key=lambda e: str(e.get("horizonte") or "9999"))
        for x in pre:
            ficha(dict(x, titulo=x["enunciado"]),
                  f'<p class="meta">Quién: {esc(x.get("quien", ""))} · Plazo: {esc(texto_fecha(x.get("horizonte"), True))} · '
                  f'Situación: {esc(x.get("situacion", "pendiente"))}</p>'
                  + (f'<p><a href="{esc(x["url"])}">Fuente original ↗</a></p>' if x.get("url") else ""), "Predicciones")
        escribir("predicciones/index.html", pagina("Predicciones", cabecera_seccion("Predicciones", nivel="h1")
                 + '<p class="intro">Qué se ha predicho sobre la IA, quién y para cuándo. Seguimos cada una con datos y las revisamos cuando vence el plazo.</p>'
                 + panel_predicciones(self, pre)
                 + '<div class="predicciones">' + "".join(tarjeta_pred(self, x) for x in pre) + "</div>", "/predicciones/", lateral=lat))

        nor = sorted(self.tipos("norma"), key=lambda e: str(e.get("fecha", "")), reverse=True)
        for x in nor:
            ficha(x, f'<p class="meta">{esc(x.get("jurisdiccion", ""))} · {esc(texto_fecha(x.get("fecha")))} · {esc(str(x.get("situacion", "")).replace("-", " "))}</p>')
        lista("normas", "Normas y compromisos", "Leyes, códigos y compromisos que regulan la IA de frontera.",
              [fila(x["id"], texto_fecha(x.get("fecha")), x["nombre"], x.get("resumen", "")) for x in nor])

        for x in self.tipos("argumento"):
            prem = "".join(f"<li>{esc(p)}</li>" for p in x.get("premisas") or [])
            ficha(x, f'<div class="argumento"><h2>Premisas</h2><ol>{prem}</ol><h2>Conclusión</h2><p>{esc(x.get("conclusion", ""))}</p></div>')
        lista("argumentos", "Argumentos", "Los razonamientos que sostienen cada postura, desmontados en premisas y conclusión.",
              [fila(x["id"], "", x["nombre"], x.get("resumen", "")) for x in self.tipos("argumento")])

        # ---- Preguntas abiertas (con las posturas)
        for p in self.d["preguntas"]:
            x = self.E[p["id"]]
            pos = ""
            for tid in p["posiciones"]:
                t = self.E[tid]
                pos += (f'<div class="postura" id="{tid}"><div class="postura-quien">{esc(t.get("quien", ""))}</div>'
                        f'<p>{esc(t.get("enunciado", ""))}</p>{self.insignias(t)}'
                        + (f'<p class="tenue">Fuente: {self.cita_fuente(t["cita"])}</p>' if t.get("cita") else "") + "</div>")
            postura = "".join(f'<div class="nuestra"><span class="meta">{esc(q.get("fecha", ""))}</span><p>{esc(limpiar(q["texto"]))}</p></div>'
                              for q in x.get("postura") or [])
            extra = ((f'<section><h2 class="titulo-seccion">Las posturas</h2>{pos}</section>' if pos else "")
                     + (f'<section><h2 class="titulo-seccion">Nuestra lectura, por ahora</h2>{postura}</section>' if postura else ""))
            ficha(dict(x, titulo=f"P{x['n']}. {x['pregunta']}", texto=x.get("texto", "")), extra, "Preguntas abiertas")
        lista("preguntas", "Preguntas abiertas", "Las grandes preguntas sin respuesta establecida, con las posturas enfrentadas y su evidencia.",
              [fila(p["id"], f"P{self.E[p['id']]['n']}", self.E[p["id"]]["pregunta"]) for p in self.d["preguntas"]])

        # ---- Autores, organizaciones, fuentes
        aut = sorted(self.tipos("autor"), key=lambda e: e["nombre"].lower())
        for x in aut:
            ficha(dict(x, titulo=x.get("nombre_completo") or x["nombre"]))
        org = sorted(self.tipos("organizacion"), key=lambda e: e["nombre"].lower())
        for x in org:
            ficha(dict(x, titulo=x.get("nombre_completo") or x["nombre"]),
                  f'<p class="meta">{esc(x.get("pais", ""))}' + (f' · <a href="{esc(x["web"])}">{esc(x["web"])} ↗</a>' if x.get("web") else "") + "</p>")
        escribir("autores/index.html", pagina("Autores y organizaciones" if org else "Autores",
                 cabecera_seccion("Autores", nivel="h1") + '<div class="lista-noticias">'
                 + "".join(fila(x["id"], "", x.get("nombre_completo") or x["nombre"], limpiar(x.get("nota", ""))) for x in aut) + "</div>"
                 + (cabecera_seccion("Organizaciones") + '<div class="lista-noticias">'
                    + "".join(fila(x["id"], "", x["nombre"], limpiar(x.get("nota", ""))) for x in org) + "</div>" if org else ""), "/autores/", lateral=lat))
        escribir("organizaciones/index.html", '<meta http-equiv="refresh" content="0; url=/autores/">')
        fue = sorted(self.tipos("fuente"), key=lambda e: e["n"])
        for x in fue:
            citan = [e["id"] for e in self.E.values() if any(f.get("f") == x["id"] for f in e.get("fuentes") or [])]
            extra = (f'<p class="meta">{esc(x.get("autor", ""))} · {esc(x.get("obra", ""))}</p>'
                     + (f'<p><a href="{esc(x["url"])}">Ver la fuente original ↗</a></p>' if x.get("url") else "")
                     + ('<section><h2>Los trabajos</h2><ul>' + "".join(f"<li>{self.obra(r)}</li>" for r in x["textos"].values())
                        + "</ul></section>" if x.get("textos") else "")
                     + (f'<section class="relaciones"><h2>Fichas que la citan ({len(citan)})</h2><ul class="columnas">'
                        + "".join(f"<li>{self.enlace(c)}</li>" for c in sorted(citan, key=lambda c: self.nombre(c).lower())) + "</ul></section>" if citan else ""))
            ficha(dict(x, titulo=x.get("corto"), texto="", resumen=None), extra)
        lista("fuentes", "Fuentes", "Las obras principales en las que se apoya todo lo que se publica aquí.",
              [fila(x["id"], x["n"], x.get("corto", "")) for x in fue])

        # ---- Filosofía: la parte filosófica del libro, más lo que hay repartido por el resto (sitio.yaml, «filosofia»)
        if FILOSOFIA:
            def tarjetas(ids):
                return '<div class="conceptos-cap amplias">' + "".join(
                    f'<a class="tarjeta-concepto" href="{self.url(c)}"><strong>{esc(self.E[c].get("titulo") or self.nombre(c))}</strong>'
                    f'<span>{esc(self.E[c].get("resumen", ""))}</span></a>' for c in ids if c in self.E) + "</div>"
            propias = [et for et in con_texto if et.get("parte") == FILOSOFIA["parte"]]
            cuerpo = "".join(f'<section><h2 class="titulo-seccion"><a href="/libro/{et["id"]}/">{esc(et["titulo"])}</a></h2>'
                             f'<p class="intro">{esc(et.get("descripcion", ""))}</p>{tarjetas(et["conceptos"])}</section>' for et in propias)
            cuerpo += "".join(f'<section><h2 class="titulo-seccion">{esc(g["titulo"])}</h2><p class="intro">{esc(g["intro"])}</p>'
                              f'{tarjetas(g["conceptos"])}</section>' for g in FILOSOFIA.get("mas") or [])
            abiertas = [p for p in self.d["preguntas"] if self.E[p["id"]]["tema"] == "filosofia"]
            cuerpo += (cabecera_seccion("Preguntas abiertas de filosofía", "/preguntas/", "Ver todas →") + '<div class="lista-noticias">'
                       + "".join(fila(p["id"], f"P{self.E[p['id']]['n']}", self.E[p["id"]]["pregunta"],
                                      f"{len(p['posiciones'])} posturas" if len(p["posiciones"]) != 1 else "1 postura") for p in abiertas) + "</div>")
            grandes = self.d.get("grandes") or []
            if grandes:
                cuerpo = self.grandes() + '<h2 class="titulo-parte">Para profundizar, tema a tema</h2>' + cuerpo
            escribir("filosofia/index.html", pagina("Filosofía: las grandes preguntas", cabecera_seccion("Las grandes preguntas", nivel="h1")
                     + f'<p class="intro grande-intro">{esc(FILOSOFIA["intro"])}</p>' + cuerpo, "/filosofia/", FILOSOFIA["intro"], lateral=lat))
            for k, g in enumerate(grandes):
                otra = grandes[(k + 1) % len(grandes)]
                filas = "".join(f"<tr><td><strong>{esc(i)}</strong></td><td>{esc(t)}</td></tr>" for i, t in g["segun"])
                pasos = "".join(f'<li><a href="{self.url(c)}"><strong>{esc(self.E[c].get("titulo") or self.nombre(c))}</strong></a>'
                                f'<span>{esc(self.E[c].get("resumen", ""))}</span></li>' for c in g["leer"] if c in self.E)
                debates = "".join(fila(self.preg_n[n], f"P{n}", self.E[self.preg_n[n]]["pregunta"]) for n in g["preguntas"] if n in self.preg_n)
                cuerpo_g = (f'<article class="entrada"><nav class="miga" aria-label="Ruta"><a href="/filosofia/">Las grandes preguntas</a></nav>'
                            f'<h1 class="titulo-entrada">{esc(g["pregunta"])}</h1><p class="entradilla">{esc(g["gancho"])}</p>'
                            + (f'<p class="aviso-apoyo">{esc(g["aviso"])}</p>' if g.get("aviso") else "")
                            + '<div class="prosa"><h2>La respuesta corta</h2>' + "".join(f"<p>{esc(t)}</p>" for t in g["respuesta"])
                            + '<h2>Qué dice cada interpretación</h2><div class="tabla"><table><thead><tr><th>Interpretación</th><th>Su respuesta</th></tr></thead>'
                            + f'<tbody>{filas}</tbody></table></div></div>'
                            + f'<h2 class="titulo-seccion">Para entenderlo a fondo</h2><p class="intro">En este orden, con las fuentes de cada cosa.</p><ol class="pasos-lectura">{pasos}</ol>'
                            + f'<h2 class="titulo-seccion">Lo que sigue sin resolverse</h2><div class="lista-noticias">{debates}</div>'
                            + f'<p class="siguiente-gran">Otra pregunta: <a href="/filosofia/{otra["id"]}/">{esc(otra["pregunta"])}</a></p></article>')
                escribir(f'filosofia/{g["id"]}/index.html', pagina(g["pregunta"], cuerpo_g, "/filosofia/", g["respuesta"][0], lateral=lat))
                indice.append({"t": g["pregunta"], "u": f'/filosofia/{g["id"]}/', "r": g["gancho"], "f": "Gran pregunta", "e": ["filosofía"], "x": " ".join(g["respuesta"])})
            indice.append({"t": "Filosofía", "u": "/filosofia/", "r": FILOSOFIA["intro"], "f": "Sección", "e": ["filosofía"], "x": ""})

        # ---- Portada de la investigación
        secciones = [("libro", "El libro", f"{len(con_texto)} capítulos para entenderlo todo desde cero"),
                     ("conceptos", "Conceptos", f"{len(conceptos)} ideas clave, de la A a la Z"),
                     ("incidentes", "Incidentes", f"{len(inc)} casos reales documentados"),
                     ("experimentos", "Experimentos", f"{len(exp)} estudios publicados"),
                     ("predicciones", "Predicciones", f"{len(pre)} pronósticos en seguimiento"),
                     ("preguntas", "Preguntas abiertas", f"{len(self.d['preguntas'])} debates con sus posturas"),
                     ("normas", "Normas", f"{len(nor)} leyes y compromisos"),
                     ("argumentos", "Argumentos", f"{len(self.tipos('argumento'))} razonamientos desmontados"),
                     ("autores", "Autores y organizaciones" if org else "Autores", f"{len(aut) + len(org)} fichas"),
                     ("fuentes", "Fuentes", f"{len(fue)} obras principales")]
        escribir("investigacion/index.html", pagina("La base de conocimiento", cabecera_seccion("La base de conocimiento", nivel="h1")
                 + f'<p class="intro">{esc(INTRO_BASE)}</p>'
                 + '<div class="secciones-base">' + "".join(
                     f'<a class="seccion-base" href="/{c}/"><strong>{esc(t)}</strong><span>{esc(s)}</span></a>' for c, t, s in secciones
                     if c not in VACIAS and not re.match(r"0 ", s))
                 + "</div>", "/investigacion/", lateral=lat))
        return indice


def texto_fecha(f, largo=False):
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre"]
    f = str(f or "")
    if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", f):
        m = meses[int(f[5:7]) - 1]
        return f"{m if largo else m[:3]} {f[:4]}"
    return f


import datetime as _dt
import math as _math

ESTADOS = {"pendiente": ("En curso", "pend"), "cumplida": ("Cumplida", "ok"), "fallida": ("Fallida", "ko"),
           "en-duda": ("En duda", "duda"), "parcial": ("Cumplida en parte", "duda")}


def _fecha(f, fin):
    """'2027' -> 31-12-2027 si fin, 1-1 si no; '2027-07' -> fin o principio de mes."""
    f = str(f or "")
    m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", f)
    if not m:
        return None
    a, me, d = int(m[1]), m[2], m[3]
    if d:
        return _dt.date(a, int(me), int(d))
    if me:
        me = int(me)
        if fin:
            sig = _dt.date(a + (me == 12), me % 12 + 1, 1)
            return sig - _dt.timedelta(days=1)
        return _dt.date(a, me, 1)
    return _dt.date(a, 12, 31) if fin else _dt.date(a, 1, 1)


def _cuenta(dias):
    if dias < 0:
        return "plazo vencido"
    if dias < 60:
        return f"faltan {dias} días"
    meses = round(dias / 30.44)
    if meses < 24:
        return f"faltan {meses} meses"
    return f"faltan {meses // 12} años y {meses % 12} meses" if meses % 12 else f"faltan {meses // 12} años"


def _progreso(ind):
    if not ind:
        return ""
    ini, act, obj = float(ind.get("inicio", 0)), float(ind["actual"]), float(ind["objetivo"])
    if ind.get("escala") == "log":
        f = lambda v: _math.log(max(v, 1e-9))
        frac = (f(act) - f(ini)) / (f(obj) - f(ini))
    else:
        frac = (act - ini) / (obj - ini)
    pct = max(0, min(1, frac)) * 100
    u = esc(ind.get("unidad", ""))
    num = lambda v: (f"{v:g}")
    nota = " (escala logarítmica)" if ind.get("escala") == "log" else ""
    return (f'<div class="progreso" title="{esc(ind.get("nombre", ""))}{nota}">'
            f'<div class="progreso-cab"><span>{esc(ind.get("nombre", "Progreso"))}</span>'
            f'<strong>{num(act)}{u} / {num(obj)}{u}</strong></div>'
            f'<div class="barra"><span style="width:{pct:.1f}%"></span></div>'
            f'<div class="progreso-pie">{round(pct)} % del camino{nota}'
            + (f' · medido en {esc(texto_fecha(ind.get("fecha"), True))}' if ind.get("fecha") else "") + "</div></div>")


def seguimiento(raiz):
    p = raiz / "datos" / "seguimiento.yaml"
    if not p.exists():
        return {}
    import yaml
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


SEG = {}


def tarjeta_pred(base, x, hoy=None):
    hoy = hoy or _dt.date.today()
    s = SEG.get(x["id"], {})
    est, cls = ESTADOS.get(str(x.get("situacion", "pendiente")), ("En curso", "pend"))
    fin = _fecha(x.get("horizonte"), True)
    cuenta = _cuenta((fin - hoy).days) if fin and cls == "pend" else ""
    titulo = s.get("corto") or x["enunciado"]
    return f"""<a class="prediccion p-{cls}" href="{base.url(x['id'])}">
<div class="prediccion-cab"><span class="sello s-{cls}">{esc(est)}</span><span class="plazo">{esc(texto_fecha(x.get('horizonte'), True) or 'sin fecha')}</span></div>
<h3>{esc(titulo)}</h3>
<p class="tenue">{esc(x['enunciado']) if s.get('corto') else ''}</p>
{_progreso(s.get('indicador'))}
<div class="prediccion-pie"><span>{esc(x.get('quien', ''))}</span>{f'<strong>{cuenta}</strong>' if cuenta else ''}</div></a>"""


def panel_predicciones(base, preds, hoy=None, completo=True, sin_cumplidas=False):
    """Marcador y línea de tiempo de las predicciones. sin_cumplidas: la línea de tiempo omite las cumplidas (el marcador las sigue contando)."""
    hoy = hoy or _dt.date.today()
    filas = []
    for x in preds:
        ini, fin = _fecha(x.get("fecha"), False), _fecha(x.get("horizonte"), True)
        if sin_cumplidas and ESTADOS.get(str(x.get("situacion", "pendiente")), ("", "pend"))[1] == "ok":
            continue
        if ini and fin:
            filas.append((x, ini, fin))
    if not filas:
        return ""
    cuenta = {}
    for x in preds:
        c = ESTADOS.get(str(x.get("situacion", "pendiente")), ("", "pend"))[1]
        cuenta[c] = cuenta.get(c, 0) + 1
    marcador = "".join(f'<div class="marca-pred m-{c}"><strong>{cuenta.get(c, 0)}</strong><span>{t}</span></div>'
                       for c, t in (("ok", "cumplidas"), ("pend", "en curso"), ("duda", "en duda"), ("ko", "fallidas")))
    a0 = min(i for _, i, _ in filas).year
    a1 = max(f for _, _, f in filas).year + 1
    t0, t1 = _dt.date(a0, 1, 1), _dt.date(a1, 1, 1)
    pos = lambda d: (d - t0).days / (t1 - t0).days * 100
    ejes = "".join(f'<span class="anio{" a-ini" if a == a0 else " a-fin" if a == a1 else ""}" style="left:{pos(_dt.date(a, 1, 1)):.2f}%">{a}</span>' for a in range(a0, a1 + 1))
    lineas = "".join(f'<span class="guia" style="left:{pos(_dt.date(a, 1, 1)):.2f}%"></span>' for a in range(a0, a1 + 1))
    hoy_p = pos(hoy)
    cuerpo = []
    for x, ini, fin in sorted(filas, key=lambda r: r[2]):
        s = SEG.get(x["id"], {})
        est, cls = ESTADOS.get(str(x.get("situacion", "pendiente")), ("En curso", "pend"))
        l, r = pos(ini), pos(fin)
        hecho = min(max(hoy_p, l), r)
        extra = ""
        if cls == "pend":
            extra = f'<span class="tramo-hecho" style="left:{l:.2f}%;width:{hecho - l:.2f}%"></span>'
        cuerpo.append(
            f'<a class="fila-pred" href="{base.url(x["id"])}">'
            f'<span class="fila-titulo"><span class="sello s-{cls}">{esc(est)}</span> {esc(s.get("corto") or x["enunciado"][:70])}</span>'
            f'<span class="pista">{lineas}<span class="tramo t-{cls}" style="left:{l:.2f}%;width:{max(r - l, 1):.2f}%"></span>{extra}'
            f'<span class="tick-hoy" style="left:{hoy_p:.2f}%"></span>'
            f'<span class="meta-pred t-{cls}" style="left:{r:.2f}%" title="Plazo: {esc(texto_fecha(x.get("horizonte"), True))}"></span></span></a>')
    return (f'<div class="panel-pred">'
            f'<div class="marcador">{marcador}</div>'
            f'<div class="cronologia"><div class="fila-ejes"><span class="fila-titulo"></span><span class="pista ejes">{ejes}'
            f'<span class="hoy-pred" style="left:{hoy_p:.2f}%">hoy</span></span></div>'
            + "".join(cuerpo)
            + '</div><p class="leyenda">Cada barra va de cuándo se hizo la predicción a su plazo. La parte rellena es el tiempo ya transcurrido, la línea discontinua marca hoy y el punto, la fecha límite.</p></div>')
