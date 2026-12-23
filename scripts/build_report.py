"""Genera el informe de Power BI (PBIR, 3 páginas) sobre el modelo.

Uso: python build_report.py CARPETA_SALIDA RUTA_TEMA_BASE.json
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

OUT, THEME = Path(sys.argv[1]), Path(sys.argv[2])
NAME = "Watch Party"
RPT = OUT / f"{NAME}.Report"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
PAGES = []


def hid(*parts):
    return hashlib.sha1("/".join(parts).encode()).hexdigest()[:20]


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def props(**kw):
    return [{"properties": {k: lit(v) for k, v in kw.items()}}]


def measure(name):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": name}},
            "queryRef": f"_Medidas.{name}"}


def column(table, col, active=True):
    p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
         "queryRef": f"{table}.{col}"}
    if active:  # solo en ejes y filtros: en una tabla ocultaría las demás columnas
        p["active"] = True
    return p


def visual(page, key, vtype, x, y, w, h, roles=None, objects=None, title=None, sort=None, sync=None):
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort[0]["field"], "direction": sort[1]}]}
    if objects:
        v["objects"] = objects
    if title:
        v["visualContainerObjects"] = {"title": props(show="true", text=f"'{title}'")}
    v["drillFilterOtherVisuals"] = True
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    name = hid(page, key)
    return {"$schema": SCHEMA + "item/report/definition/visualContainer/2.15.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": 0, "height": h, "width": w}, "visual": v}


def textbox(p, key, text, x, y, w, h, size, bold=False):
    style = {"fontSize": size, **({"fontWeight": "bold"} if bold else {})}
    return visual(p, key, "textbox", x, y, w, h, objects={"general": [{"properties": {
        "paragraphs": [{"textRuns": [{"value": text, "textStyle": style}]}]}}]})


def cards(p, names, y):
    return [visual(p, "card " + m, "card", 20 + i * 255, y, 245, 95, {"Values": [measure(m)]},
                   objects={"labels": props(fontSize="22D", labelDisplayUnits="1D"), "categoryLabels": props(show="true")})
            for i, m in enumerate(names)]


def slicer(p, name, field, mode, y, h):
    return visual(p, "slicer " + name, "slicer", 1040, y, 225, h, {"Values": [field]},
                  objects={"data": props(mode=f"'{mode}'"), "header": props(text=f"'{name}'")}, sync=name)


def frame(p, subtitle):
    return [textbox(p, "titulo", "Uso de una plataforma de watch party", 20, 0, 700, 52, "18pt", True),
            textbox(p, "subtitulo", subtitle, 20, 44, 1000, 38, "11pt"),
            visual(p, "periodo", "card", 1040, 12, 225, 40, {"Values": [measure("Período con datos")]},
                   objects={"labels": props(fontSize="11D"), "categoryLabels": props(show="false")}),
            slicer(p, "Período", column("Dim_Fecha", "Fecha"), "Between", 75, 115),
            slicer(p, "Duración de la sesión", column("Fact_Sesiones", "Duración"), "Basic", 200, 130)]


def chart(p, key, vtype, box, roles, title, sort=None, labels=False, categorical=False):
    objects = {"labels": props(show="true" if labels else "false")}
    if categorical:
        objects["categoryAxis"] = props(axisType="'Categorical'")
    return visual(p, key, vtype, *box, roles, objects, title, sort)


p = "resumen"
PAGES.append((p, "Resumen", frame(p, "Volumen y duración de las sesiones") +
    cards(p, ["Sesiones", "Conexiones", "Horas vistas", "Pico de usuarios"], 80) +
    cards(p, ["Duración media de sesión (min)", "% Sesiones breves", "% Sesiones grupales",
              "% Conexiones en grupo"], 185) + [
    chart(p, "sesiones tramo", "clusteredColumnChart", (20, 295, 430, 410),
          {"Category": [column("Fact_Sesiones", "Tramo")], "Y": [measure("Sesiones")]},
          "Sesiones por duración (minutos)", (column("Fact_Sesiones", "Tramo"), "Ascending"), True),
    visual(p, "tabla meses", "tableEx", 460, 295, 560, 410,
           {"Values": [column("Dim_Fecha", "Año-Mes", False), measure("Sesiones"), measure("Horas vistas"),
                       measure("Permanencia media (min)"), measure("% Sesiones grupales")]},
           title="Resultados por mes")]))

p = "evolucion"
PAGES.append((p, "Evolución", frame(p, "Actividad por día y por hora") + [
    chart(p, "sesiones dia", "lineChart", (20, 80, 1000, 205),
          {"Category": [column("Dim_Fecha", "Fecha")], "Y": [measure("Sesiones")]}, "Sesiones por día"),
    chart(p, "pico dia", "lineChart", (20, 290, 1000, 205),
          {"Category": [column("Dim_Fecha", "Fecha")], "Y": [measure("Pico de usuarios")]}, "Pico de usuarios conectados a la vez, por día"),
    chart(p, "sesiones hora", "clusteredColumnChart", (20, 500, 600, 210),
          {"Category": [column("Fact_Sesiones", "Hora")], "Y": [measure("Sesiones")]},
          "Sesiones por hora de inicio", (column("Fact_Sesiones", "Hora"), "Ascending"), categorical=True),
    chart(p, "sesiones semana", "clusteredColumnChart", (630, 500, 390, 210),
          {"Category": [column("Dim_Fecha", "Día")], "Y": [measure("Sesiones")]},
          "Sesiones por día de la semana", (column("Dim_Fecha", "Día"), "Ascending"))]))

p = "grupos"
PAGES.append((p, "Ver en grupo", frame(p, "¿Cuánto más se mira cuando se mira con otros?") +
    cards(p, ["Sesiones grupales", "Conexiones por sesión", "Tiempo adicional %",
              "Espera del primer invitado (min)"], 80) + [
    visual(p, "tabla tamano", "tableEx", 20, 185, 1000, 200,
           {"Values": [column("Fact_Sesiones", "Tamaño", False), measure("Sesiones"), measure("Conexiones"),
                       measure("Horas vistas"), measure("Duración media de sesión (min)"),
                       measure("Permanencia media (min)"), measure("Tiempo adicional %")]},
           title="Resultados según el tamaño de la sala (máximo de usuarios a la vez)",
           sort=(column("Fact_Sesiones", "Tamaño"), "Ascending")),
    chart(p, "tipo tramo", "hundredPercentStackedColumnChart", (20, 395, 560, 315),
          {"Category": [column("Fact_Sesiones", "Tramo")], "Y": [measure("Sesiones")],
           "Series": [column("Fact_Sesiones", "Tipo")]},
          "Sesiones grupales e individuales según la duración (minutos)",
          (column("Fact_Sesiones", "Tramo"), "Ascending")),
    chart(p, "grupo semana", "clusteredColumnChart", (590, 395, 430, 315),
          {"Category": [column("Dim_Fecha", "Día")], "Y": [measure("% Conexiones en grupo")]},
          "Conexiones en grupo por día de la semana", (column("Dim_Fecha", "Día"), "Ascending"), True)]))


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


if RPT.exists():
    shutil.rmtree(RPT)
theme = RPT / "StaticResources" / "SharedResources" / "BaseThemes" / "CY21SU04.json"
theme.parent.mkdir(parents=True)
theme.write_bytes(THEME.read_bytes())
dump(RPT / "definition.pbir",
     {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
dump(RPT / ".platform", {
    "$schema": SCHEMA + "gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": NAME},
    "config": {"version": "2.0", "logicalId": "5b0c7a7e-93d1-4c1e-a2f4-6d1e0b8f3c27"}})
DEF = RPT / "definition"
dump(DEF / "version.json", {"$schema": SCHEMA + "item/report/definition/versionMetadata/1.0.0/schema.json",
                            "version": "2.0.0"})
dump(DEF / "report.json", {
    "$schema": SCHEMA + "item/report/definition/report/3.4.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "CY21SU04", "reportVersionAtImport": {
        "visual": "1.8.58", "report": "2.0.58", "page": "1.3.58"}, "type": "SharedResources"}},
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [
        {"name": "CY21SU04", "path": "BaseThemes/CY21SU04.json", "type": "BaseTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                 "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                 "useEnhancedTooltips": True}})
ids = {key: hid("page", key) for key, _, _ in PAGES}
dump(DEF / "pages" / "pages.json", {
    "$schema": SCHEMA + "item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": list(ids.values()), "activePageName": ids["resumen"]})
for key, display, visuals in PAGES:
    base = DEF / "pages" / ids[key]
    dump(base / "page.json", {
        "$schema": SCHEMA + "item/report/definition/page/2.1.0/schema.json", "name": ids[key],
        "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280})
    for z, v in enumerate(visuals, 1):
        v["position"]["z"] = z * 1000
        dump(base / "visuals" / v["name"] / "visual.json", v)
dump(OUT / f"{NAME}.pbip", {
    "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
    "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
(OUT / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")
print(f"{len(PAGES)} páginas, {sum(len(v) for _, _, v in PAGES)} visuales")
