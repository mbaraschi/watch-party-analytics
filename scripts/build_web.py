"""Genera la versión web del tablero (un solo archivo HTML, sin dependencias).

Uso: python build_web.py CARPETA_DATOS SALIDA.html
Los datos se agregan por día, hora, tamaño de sala y duración: la página no
incluye identificadores ni usuarios.
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

LIMITES = [60, 300, 600, 1800, 3600]  # segundos: mismos tramos que en Power BI
DATOS, SALIDA = Path(sys.argv[1]), Path(sys.argv[2])


def leer(nombre):
    with open(DATOS / nombre, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


celdas, clave_de, picos = defaultdict(lambda: [0, 0, 0, 0]), {}, defaultdict(int)
for h in leer("concurrencia.csv"):
    picos[h["Fecha"]] = max(picos[h["Fecha"]], int(h["Pico_Usuarios"]))
inicio, fin = date.fromisoformat(min(picos)), date.fromisoformat(max(picos))
dias = [str(inicio + timedelta(days=i)) for i in range((fin - inicio).days + 1)]
for s in leer("sesiones.csv"):
    segundos = int(s["Duracion_s"])
    clave = (dias.index(s["Inicio"][:10]), int(s["Inicio"][11:13]), min(int(s["Max_Usuarios"]), 4) - 1,
             sum(segundos >= x for x in LIMITES))
    clave_de[s["ID_Sesion"]] = clave
    celdas[clave][0] += 1
    celdas[clave][3] += segundos
for c in leer("conexiones.csv"):
    celda = celdas[clave_de[c["ID_Sesion"]]]
    celda[1] += 1
    celda[2] += int(c["Duracion_s"])
datos = {"dias": dias, "picos": [picos[d] for d in dias],
         "celdas": [[*k, *v] for k, v in sorted(celdas.items())]}
plantilla = (Path(__file__).parent / "web" / "plantilla.html").read_text(encoding="utf-8")
SALIDA.write_text(plantilla.replace("/*DATOS*/", json.dumps(datos, separators=(",", ":"))),
                  encoding="utf-8", newline="\n")
print(f"{SALIDA}: {len(celdas):,} celdas, {SALIDA.stat().st_size / 1024:.0f} KB")
