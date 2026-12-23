"""Limpia los reportes crudos y genera las tablas que leen los tableros.

Uso: python limpiar_reportes.py CARPETA_DATOS
Lee CARPETA_DATOS/crudos/report_*.csv y escribe sesiones.csv, conexiones.csv y
concurrencia.csv en CARPETA_DATOS. Solo usa la biblioteca estándar de Python.
"""
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

RECONEXION = timedelta(seconds=10)  # un corte menor cuenta como la misma conexión
FORMATO = "%Y-%m-%d %H:%M:%S"


def fecha(texto):
    return datetime.strptime(texto, FORMATO)


def cliente_de(archivo):
    """report_NombreCliente_AAAAMM_AAAAMM.csv -> Nombre Cliente"""
    nombre = archivo.stem.split("_")[1]
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nombre)


def leer(archivo):
    """Agrupa las filas (una por usuario conectado) en sesiones."""
    sesiones, descartadas = {}, 0
    with open(archivo, encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f)
        next(lector)
        for fila in lector:
            try:
                # Se cuenta desde el final: un nombre puede tener comas sin comillas
                inicio, fin = fecha(fila[2]), fecha(fila[3])
                ingreso, salida = fecha(fila[-3]), fecha(fila[-2])
                maximo = int(fila[5])
            except (ValueError, IndexError):
                descartadas += 1
                continue
            s = sesiones.setdefault(fila[0], {"inicio": inicio, "fin": fin,
                                              "maximo": 0, "conexiones": []})
            s["maximo"] = max(s["maximo"], maximo)
            s["conexiones"].append({"id": fila[6], "usuario": ",".join(fila[7:-3]),
                                    "ingreso": ingreso, "salida": salida})
    return sesiones, descartadas


def unir_reconexiones(conexiones):
    """Une las conexiones del mismo usuario separadas por un corte muy breve."""
    resultado, por_usuario = [], defaultdict(list)
    for c in sorted(conexiones, key=lambda c: c["ingreso"]):
        previas = [p for p in por_usuario[c["usuario"]]
                   if timedelta(0) <= c["ingreso"] - p["salida"] < RECONEXION]
        if previas:
            ultima = max(previas, key=lambda p: p["salida"])
            ultima["salida"] = max(ultima["salida"], c["salida"])
        else:
            resultado.append(c)
            por_usuario[c["usuario"]].append(c)
    return resultado


def pico_por_hora(intervalos):
    """Máximo de intervalos abiertos a la vez en cada hora con actividad."""
    eventos = sorted([(a, 1) for a, _ in intervalos] + [(b, -1) for _, b in intervalos],
                     key=lambda e: (e[0], e[1]))
    picos, abiertos, hora = defaultdict(int), 0, None
    for momento, cambio in eventos:
        actual = momento.replace(minute=0, second=0)
        # Lo que sigue abierto también cuenta en las horas sin eventos
        while hora and hora < actual:
            hora += timedelta(hours=1)
            if abiertos:
                picos[hora] = max(picos[hora], abiertos)
        hora = actual
        abiertos += cambio
        picos[hora] = max(picos[hora], abiertos)
    return picos


def escribir(ruta, encabezado, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(encabezado)
        w.writerows(filas)
    print(f"{ruta.name}: {len(filas):,} filas")


def main():
    datos = Path(sys.argv[1])
    sesiones, conexiones, concurrencia = [], [], []
    for archivo in sorted((datos / "crudos").glob("report_*.csv")):
        cliente = cliente_de(archivo)
        leidas, descartadas = leer(archivo)
        validas = {i: s for i, s in leidas.items() if s["maximo"] > 0}
        ab_ses, ab_con = [], []
        for id_sesion, s in validas.items():
            esperas = [c["ingreso"] - s["inicio"] for c in s["conexiones"]
                       if c["ingreso"] > s["inicio"]]
            anfitriones = sum(c["ingreso"] == s["inicio"] for c in s["conexiones"])
            sesiones.append([id_sesion, cliente, s["inicio"], s["fin"], s["maximo"], anfitriones,
                             int((s["fin"] - s["inicio"]).total_seconds()),
                             int(min(esperas).total_seconds()) if esperas else ""])
            ab_ses.append((s["inicio"], s["fin"]))
            for c in unir_reconexiones(s["conexiones"]):
                duracion = int((c["salida"] - c["ingreso"]).total_seconds())
                conexiones.append([c["id"], id_sesion, c["usuario"], c["ingreso"], c["salida"],
                                   max(0, duracion)])
                if duracion >= 0:
                    ab_con.append((c["ingreso"], c["salida"]))
        ses, con = pico_por_hora(ab_ses), pico_por_hora(ab_con)
        for h in sorted(set(ses) | set(con)):
            concurrencia.append([cliente, h.date(), h.hour, ses.get(h, 0), con.get(h, 0)])
        print(f"{cliente}: {len(validas):,} sesiones, {len(leidas) - len(validas)} sin usuarios, "
              f"{descartadas} filas ilegibles")
    escribir(datos / "sesiones.csv", ["ID_Sesion", "Cliente", "Inicio", "Fin", "Max_Usuarios",
             "Anfitriones", "Duracion_s", "Primer_Invitado_s"], sesiones)
    escribir(datos / "conexiones.csv", ["ID_Conexion", "ID_Sesion", "Usuario", "Ingreso", "Salida",
             "Duracion_s"], conexiones)
    escribir(datos / "concurrencia.csv", ["Cliente", "Fecha", "Hora", "Pico_Sesiones",
             "Pico_Usuarios"], concurrencia)


if __name__ == "__main__":
    main()
