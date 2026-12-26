"""Exporta la base de conocimiento a un único JSON para el visor.

Uso:  python herramientas/exportar_visor.py [carpeta_conocimiento] [carpeta_salida]
Por defecto lee de conocimiento/ y escribe en _exportado/:
  _exportado/datos.json      todo lo que necesita la plantilla del visor
  _exportado/figuras/*       copia de las figuras (sin sus fichas .yaml)

Es un archivo generado: no se edita a mano. Lo usa visor/construir.py (lo escribe el chat del visor).

Contenido de datos.json:
  actualizado, vocabulario (dominios, estados, evidencia…, relaciones con su inversa), macros,
  temas, guia (intro, partes, etapas), capitulos {etapa: {titulo, actualizado, texto}},
  entidades {id: {...cabecera, "texto": cuerpo, "entrantes": [{tipo, de, nota}]}},
  orden (ids de conceptos en el orden de lectura), preguntas (con sus posiciones, ya ordenadas),
  recorridos, cambios, figuras (fichas).
"""
import json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from comun import cargar_base, leer_yaml, leer_md, textos_de_fuente

raiz = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "conocimiento")
salida = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "_exportado")
base = {k: v[0] for k, v in cargar_base(raiz).items()}
voc = leer_yaml(raiz / "esquema/vocabulario.yaml")
guia = leer_yaml(raiz / "libro/guia.yaml")
guia["etapas"] = guia.get("etapas") or []
reg = leer_yaml(raiz / "registro/cambios.yaml")

# Relaciones entrantes: cada relación se declara en un solo lado, así que la vecindad
# de una entidad incluye también las que le apuntan (con el nombre de la inversa).
entrantes = {}
for e in base.values():
    for r in e["cab"].get("relaciones", []) or []:
        entrantes.setdefault(r["a"], []).append(
            {"tipo": r["tipo"], "inversa": voc["relaciones"][r["tipo"]]["inversa"], "de": e["cab"]["id"],
             **({"nota": r["nota"]} if "nota" in r else {})})

entidades = {}
for eid, e in sorted(base.items()):
    d = dict(e["cab"])
    d["texto"] = e["cuerpo"]
    d["entrantes"] = entrantes.get(eid, [])
    if d["tipo"] == "fuente":  # trabajos que reúne, por la letra con que se citan
        d["textos"] = textos_de_fuente(e["cuerpo"])
    entidades[eid] = d

orden = [c for et in guia["etapas"] for c in et["conceptos"]]

tesis_por_p = {}
for d in entidades.values():
    if d["tipo"] == "tesis" and d.get("pregunta"):
        tesis_por_p.setdefault(d["pregunta"], []).append(d["id"])
preguntas = []
for d in sorted((d for d in entidades.values() if d["tipo"] == "pregunta"), key=lambda d: d["n"]):
    preguntas.append({"id": d["id"], "n": d["n"],
                      "posiciones": sorted(tesis_por_p.get(d["id"], []), key=lambda t: entidades[t].get("orden", 0))})

capitulos = {}
for f in sorted((raiz / "libro/capitulos").glob("*.md")):
    cab, cuerpo = leer_md(f)
    capitulos[cab["etapa"]] = {"titulo": cab.get("titulo"), "actualizado": cab.get("actualizado"), "texto": cuerpo}

(salida / "figuras").mkdir(parents=True, exist_ok=True)
figuras = []
for f in sorted((raiz / "figuras").glob("*")):
    if f.suffix == ".yaml":
        figuras.append(leer_yaml(f))
    elif f.is_file() and not f.name.startswith("."):
        shutil.copy2(f, salida / "figuras" / f.name)

datos = {
    "actualizado": reg["actualizado"],
    "vocabulario": voc,
    "macros": leer_yaml(raiz / "esquema/macros-latex.yaml"),
    "temas": leer_yaml(raiz / "libro/temas.yaml"),
    "guia": guia,
    "capitulos": capitulos,
    "entidades": entidades,
    "orden": orden,
    "preguntas": preguntas,
    "recorridos": [leer_yaml(f) for f in sorted((raiz / "libro/recorridos").glob("*.yaml"))],
    "cambios": reg["cambios"],
    "grandes": leer_yaml(raiz / "libro/grandes-preguntas.yaml") if (raiz / "libro/grandes-preguntas.yaml").exists() else [],
    "figuras": figuras,
}
if (raiz / "libro/autores-visor.yaml").exists():
    datos["autores_visor"] = leer_yaml(raiz / "libro/autores-visor.yaml")
(salida / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
cuenta = {}
for d in entidades.values():
    cuenta[d["tipo"]] = cuenta.get(d["tipo"], 0) + 1
print(f"Exportado a {salida}/datos.json: " + (", ".join(f"{v} {k}" for k, v in sorted(cuenta.items())) or "sin entidades") + ".")
