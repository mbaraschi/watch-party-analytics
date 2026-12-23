"""Cálculo de referencia de las métricas, independiente de Power BI.

Uso: python metricas_ref.py CARPETA_DATOS [SALIDA.md]
Implementa docs/metricas.md con pandas; sirve para verificar el tablero.
"""
import sys
from pathlib import Path

import pandas as pd

D = Path(sys.argv[1])
ses = pd.read_csv(D / "sesiones.csv")
con = pd.read_csv(D / "conexiones.csv")
hor = pd.read_csv(D / "concurrencia.csv")
con = con.merge(ses[["ID_Sesion", "Cliente", "Max_Usuarios"]], on="ID_Sesion", validate="m:1")


def num(v, d=0):
    return f"{v:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def metricas(s, c, h):
    g, gc = s[s.Max_Usuarios > 1], c[c.Max_Usuarios > 1]
    return {
        "Sesiones": num(len(s)),
        "Conexiones": num(len(c)),
        "Horas vistas": num(c.Duracion_s.sum() / 3600, 1),
        "Pico de usuarios": num(h.Pico_Usuarios.max()),
        "Pico de sesiones": num(h.Pico_Sesiones.max()),
        "Duración media de sesión (min)": num(s.Duracion_s.mean() / 60, 2),
        "Permanencia media (min)": num(c.Duracion_s.mean() / 60, 2),
        "Conexiones por sesión": num(len(c) / len(s), 2),
        "Sesiones grupales": num(len(g)),
        "% Sesiones grupales": num(100 * len(g) / len(s), 1) + " %",
        "% Conexiones en grupo": num(100 * len(gc) / len(c), 1) + " %",
        "Tiempo adicional %": num(100 * max(0, c.Duracion_s.sum() / s.Duracion_s.sum() - 1), 1) + " %",
        "Espera del primer invitado (min)": num(g.Primer_Invitado_s.mean() / 60, 2),
        "% Sesiones breves": num(100 * (s.Duracion_s < 60).mean(), 1) + " %",
    }


grupos = {"Todos": metricas(ses, con, hor)}
for cl in sorted(ses.Cliente.unique()) if ses.Cliente.nunique() > 1 else []:
    grupos[cl] = metricas(ses[ses.Cliente == cl], con[con.Cliente == cl], hor[hor.Cliente == cl])
lineas = ["# Valores de referencia", "",
          "Calculados con [`scripts/metricas_ref.py`](../scripts/metricas_ref.py), sin filtros de fecha ni de "
          "duración. El tablero debe mostrar los mismos números.", "",
          "| Métrica | " + " | ".join(grupos) + " |", "| --- |" + " ---: |" * len(grupos)]
for m in grupos["Todos"]:
    lineas.append(f"| {m} | " + " | ".join(g[m] for g in grupos.values()) + " |")
texto = "\n".join(lineas) + "\n"
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(texto, encoding="utf-8")
print(texto)
