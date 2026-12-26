#!/usr/bin/env python3
"""Trae al blog la base de conocimiento.

Uso (desde la carpeta del blog):
    python herramientas/importar_base.py RUTA_A_MUCHOS_MUNDOS

Ejecuta el exportador (herramientas/exportar_base.py, con comun.py de la base) y guarda:
  - datos/base.json       capítulos, conceptos y demás fichas (sin notas internas)
  - estatico/figuras/     las figuras SVG
No copia nada más: ni claude/, ni herramientas/, ni el registro de cambios.
"""
import json, pathlib, shutil, subprocess, sys, tempfile

# Campos de trabajo que no se publican.
CAMPOS_INTERNOS = {"falta", "redaccion", "origen", "leido"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    base = pathlib.Path(sys.argv[1]).resolve()
    blog = pathlib.Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory() as tmp:
        # El exportador va con el blog (herramientas/exportar_base.py) y usa comun.py de la base.
        import os
        env = dict(os.environ, PYTHONPATH=str(base / "herramientas"))
        subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("exportar_base.py")),
                        str(base / "conocimiento"), tmp], check=True, stdout=subprocess.DEVNULL, env=env)
        datos = json.loads((pathlib.Path(tmp) / "datos.json").read_text(encoding="utf-8"))
        for clave in ("cambios", "recorridos"):
            datos.pop(clave, None)
        for e in datos["entidades"].values():
            for c in CAMPOS_INTERNOS:
                e.pop(c, None)
            if e["tipo"] == "concepto":  # la nota de un concepto es de trabajo; se publica su resumen
                e.pop("nota", None)
            if e["tipo"] in ("fuente", "tesis"):  # notas de lectura y de trabajo
                e["texto"] = ""
        (blog / "datos").mkdir(exist_ok=True)
        (blog / "datos" / "base.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        figs = blog / "estatico" / "figuras"
        if figs.exists():
            shutil.rmtree(figs)
        figs.mkdir(parents=True)
        n = 0
        for svg in (pathlib.Path(tmp) / "figuras").glob("*.svg"):
            shutil.copy2(svg, figs / svg.name)
            n += 1
    print(f"Correcto. {len(datos['entidades'])} fichas, {len(datos['capitulos'])} capítulos, {n} figuras.")


if __name__ == "__main__":
    main()
