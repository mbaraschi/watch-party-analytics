"""Genera el modelo semántico (PBIP/TMDL) que lee los CSV publicados.

Uso: python build_model.py CARPETA_SALIDA
"""
import json
import sys
import textwrap
import uuid
from pathlib import Path

NAME = "Watch Party"
SM = Path(sys.argv[1]) / f"{NAME}.SemanticModel"
DEF = SM / "definition"
URL = "https://raw.githubusercontent.com/mbaraschi/watch-party-analytics/main/datos/"
NS = uuid.UUID("0d6c1f0a-7f5e-4b43-8a55-2b1d9a7c4e11")
TMDL_TYPE = {"int": "int64", "text": "string", "date": "dateTime", "datetime": "dateTime", "num": "double"}
FORMAT = {"int": "0", "date": "dd/mm/yyyy", "datetime": "dd/mm/yyyy hh:nn:ss", "num": "0.00"}


def tag(*parts):
    """lineageTag estable (mismo valor en cada regeneración)."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name):
    """Nombre de objeto TMDL, entre comillas si hace falta."""
    return name if name.isascii() and name.replace("_", "").isalnum() else "'" + name.replace("'", "''") + "'"


def ind(text, n):
    lines = textwrap.dedent(text).strip("\n").split("\n")
    return "\n".join("\t" * n + line if line.strip() else "" for line in lines)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- Tablas
# nombre -> (origen, columnas {nombre: (tipo, opciones)}, es calculada)
TRAMO = """each if [Duracion_s] < 60 then "Menos de 1" else if [Duracion_s] < 300 then "1 a 5"
        else if [Duracion_s] < 600 then "5 a 10" else if [Duracion_s] < 1800 then "10 a 30"
        else if [Duracion_s] < 3600 then "30 a 60" else "60 o más", type text"""
ORDEN = """each if [Duracion_s] < 60 then 1 else if [Duracion_s] < 300 then 2 else if [Duracion_s] < 600 then 3
        else if [Duracion_s] < 1800 then 4 else if [Duracion_s] < 3600 then 5 else 6, Int64.Type"""
OCULTA = {"hidden": True}
TABLES = {
    "Dim_Cliente": ("""
let
    Origen = LeerCSV("sesiones.csv"),
    Clientes = Table.Distinct(Table.SelectColumns(Origen, {"Cliente"})),
    Tipos = Table.TransformColumnTypes(Clientes, {{"Cliente", type text}}, "en-US")
in
    Tipos
""", {"Cliente": ("text", {})}, False),
    "Fact_Sesiones": (f"""
let
    Origen = LeerCSV("sesiones.csv"),
    Tipos = Table.TransformColumnTypes(Origen, {{{{"ID_Sesion", type text}}, {{"Cliente", type text}}, {{"Inicio", type datetime}}, {{"Fin", type datetime}}, {{"Max_Usuarios", Int64.Type}}, {{"Anfitriones", Int64.Type}}, {{"Duracion_s", Int64.Type}}, {{"Primer_Invitado_s", Int64.Type}}}}, "en-US"),
    Fecha = Table.AddColumn(Tipos, "Fecha", each DateTime.Date([Inicio]), type date),
    Hora = Table.AddColumn(Fecha, "Hora", each Time.Hour([Inicio]), Int64.Type),
    Tipo = Table.AddColumn(Hora, "Tipo", each if [Max_Usuarios] > 1 then "Grupal" else "Individual", type text),
    Tamano = Table.AddColumn(Tipo, "Tamaño", each if [Max_Usuarios] >= 4 then "4 o más" else Text.From([Max_Usuarios]), type text),
    Breve = Table.AddColumn(Tamano, "Duración", each if [Duracion_s] < 60 then "Menos de 1 minuto" else "1 minuto o más", type text),
    Tramo = Table.AddColumn(Breve, "Tramo", {TRAMO}),
    Orden = Table.AddColumn(Tramo, "Tramo_Orden", {ORDEN})
in
    Orden
""", {"ID_Sesion": ("text", OCULTA), "Cliente": ("text", OCULTA), "Inicio": ("datetime", {}),
      "Fin": ("datetime", {}), "Max_Usuarios": ("int", {}), "Anfitriones": ("int", {}),
      "Duracion_s": ("int", OCULTA), "Primer_Invitado_s": ("int", OCULTA), "Fecha": ("date", OCULTA),
      "Hora": ("int", {}), "Tipo": ("text", {}), "Tamaño": ("text", {}), "Duración": ("text", {}),
      "Tramo": ("text", {"sortBy": "Tramo_Orden"}), "Tramo_Orden": ("int", OCULTA)}, False),
    "Fact_Conexiones": ("""
let
    Origen = LeerCSV("conexiones.csv"),
    Tipos = Table.TransformColumnTypes(Origen, {{"ID_Conexion", type text}, {"ID_Sesion", type text}, {"Usuario", type text}, {"Ingreso", type datetime}, {"Salida", type datetime}, {"Duracion_s", Int64.Type}}, "en-US")
in
    Tipos
""", {"ID_Conexion": ("text", OCULTA), "ID_Sesion": ("text", OCULTA), "Usuario": ("text", {}),
      "Ingreso": ("datetime", {}), "Salida": ("datetime", {}), "Duracion_s": ("int", OCULTA)}, False),
    "Fact_Concurrencia": ("""
let
    Origen = LeerCSV("concurrencia.csv"),
    Tipos = Table.TransformColumnTypes(Origen, {{"Cliente", type text}, {"Fecha", type date}, {"Hora", Int64.Type}, {"Pico_Sesiones", Int64.Type}, {"Pico_Usuarios", Int64.Type}}, "en-US")
in
    Tipos
""", {"Cliente": ("text", OCULTA), "Fecha": ("date", OCULTA), "Hora": ("int", {}),
      "Pico_Sesiones": ("int", OCULTA), "Pico_Usuarios": ("int", OCULTA)}, False),
    "Dim_Fecha": ("""
ADDCOLUMNS (
    SELECTCOLUMNS ( CALENDAR ( MIN ( Fact_Concurrencia[Fecha] ), MAX ( Fact_Concurrencia[Fecha] ) ), "Fecha", [Date] ),
    "Año", YEAR ( [Fecha] ),
    "Año-Mes", FORMAT ( [Fecha], "yyyy-mm" ),
    "Día", SWITCH ( WEEKDAY ( [Fecha], 2 ), 1, "Lun", 2, "Mar", 3, "Mié", 4, "Jue", 5, "Vie", 6, "Sáb", 7, "Dom" ),
    "Día_Orden", WEEKDAY ( [Fecha], 2 )
)
""", {"Fecha": ("date", {"key": True}), "Año": ("int", {}), "Año-Mes": ("text", {}),
      "Día": ("text", {"sortBy": "Día_Orden"}), "Día_Orden": ("int", OCULTA)}, True)}

RELS = [("Fact_Conexiones", "ID_Sesion", "Fact_Sesiones", "ID_Sesion"),
        ("Fact_Sesiones", "Cliente", "Dim_Cliente", "Cliente"),
        ("Fact_Sesiones", "Fecha", "Dim_Fecha", "Fecha"),
        ("Fact_Concurrencia", "Cliente", "Dim_Cliente", "Cliente"),
        ("Fact_Concurrencia", "Fecha", "Dim_Fecha", "Fecha")]

# ---------------------------------------------------------------- Medidas
GRUPAL = 'KEEPFILTERS ( Fact_Sesiones[Tipo] = "Grupal" )'
MEASURES = [  # nombre, carpeta, formato, DAX
    ("Sesiones", "Volumen", "#,0", "COUNTROWS ( Fact_Sesiones )"),
    ("Conexiones", "Volumen", "#,0", "COUNTROWS ( Fact_Conexiones )"),
    ("Horas vistas", "Volumen", "#,0.0", "DIVIDE ( SUM ( Fact_Conexiones[Duracion_s] ), 3600 )"),
    ("Pico de usuarios", "Volumen", "#,0", "MAX ( Fact_Concurrencia[Pico_Usuarios] )"),
    ("Pico de sesiones", "Volumen", "#,0", "MAX ( Fact_Concurrencia[Pico_Sesiones] )"),
    ("Duración media de sesión (min)", "Duración", "#,0.00", "DIVIDE ( AVERAGE ( Fact_Sesiones[Duracion_s] ), 60 )"),
    ("Permanencia media (min)", "Duración", "#,0.00", "DIVIDE ( AVERAGE ( Fact_Conexiones[Duracion_s] ), 60 )"),
    ("% Sesiones breves", "Duración", "0.0%",
     "DIVIDE ( CALCULATE ( [Sesiones], KEEPFILTERS ( Fact_Sesiones[Duracion_s] < 60 ) ), [Sesiones] )"),
    ("Conexiones por sesión", "Grupos", "#,0.00", "DIVIDE ( [Conexiones], [Sesiones] )"),
    ("Sesiones grupales", "Grupos", "#,0", f"CALCULATE ( [Sesiones], {GRUPAL} )"),
    ("% Sesiones grupales", "Grupos", "0.0%", "DIVIDE ( [Sesiones grupales], [Sesiones] )"),
    ("% Conexiones en grupo", "Grupos", "0.0%",
     f"DIVIDE ( CALCULATE ( [Conexiones], {GRUPAL} ), [Conexiones] )"),
    ("Tiempo adicional %", "Grupos", "0.0%", """
VAR usuarios = SUM ( Fact_Conexiones[Duracion_s] )
VAR sesiones = SUM ( Fact_Sesiones[Duracion_s] )
RETURN
    IF ( sesiones > 0, MAX ( 0, DIVIDE ( usuarios - sesiones, sesiones ) ) )
"""),
    ("Espera del primer invitado (min)", "Grupos", "#,0.00",
     f"DIVIDE ( CALCULATE ( AVERAGE ( Fact_Sesiones[Primer_Invitado_s] ), {GRUPAL} ), 60 )"),
    ("Período con datos", "Textos", "",
     'FORMAT ( MIN ( Fact_Sesiones[Fecha] ), "dd/mm/yyyy" ) & " – " & FORMAT ( MAX ( Fact_Sesiones[Fecha] ), "dd/mm/yyyy" )')]


def column_tmdl(table, name, ctype, opts, calculated):
    out = [f"\tcolumn {q(name)}", f"\t\tdataType: {TMDL_TYPE[ctype]}"]
    if opts.get("key"):
        out.append("\t\tisKey")
    if opts.get("hidden"):
        out.append("\t\tisHidden")
    if ctype in FORMAT:
        out.append(f"\t\tformatString: {FORMAT[ctype]}")
    out += [f"\t\tlineageTag: {tag(table, name)}", "\t\tsummarizeBy: none"]
    if calculated:
        out += ["\t\tisNameInferred", f"\t\tsourceColumn: [{name}]"]
    else:
        out.append(f"\t\tsourceColumn: {name}")
    if opts.get("sortBy"):
        out.append(f"\t\tsortByColumn: {q(opts['sortBy'])}")
    return "\n".join(out + ["", "\t\tannotation SummarizationSetBy = Automatic", ""])


for name, (source, columns, calculated) in TABLES.items():
    out = [f"table {q(name)}"]
    if name == "Dim_Fecha":
        out.append("\tdataCategory: Time")
    out += [f"\tlineageTag: {tag(name)}", ""]
    out += [column_tmdl(name, c, t, o, calculated) for c, (t, o) in columns.items()]
    out += [f"\tpartition {q(name)} = {'calculated' if calculated else 'm'}", "\t\tmode: import", "\t\tsource =",
            ind(source, 4), ""]
    if not calculated:
        out += ["\tannotation PBI_ResultType = Table", ""]
    write(DEF / "tables" / f"{name}.tmdl", "\n".join(out))

out = ["table _Medidas", f"\tlineageTag: {tag('_Medidas')}", ""]
for name, folder, fmt, dax in MEASURES:
    out += [f"\tmeasure {q(name)} =", ind(dax, 3)]
    if fmt:
        out.append(f"\t\tformatString: {fmt}")
    out += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {tag('_Medidas', name)}", ""]
out += ["\tcolumn Value", "\t\tdataType: int64", "\t\tisHidden", f"\t\tlineageTag: {tag('_Medidas', 'Value')}",
        "\t\tsummarizeBy: none", "\t\tisNameInferred", "\t\tsourceColumn: [Value]", "",
        "\t\tannotation SummarizationSetBy = Automatic", "",
        "\tpartition _Medidas = calculated", "\t\tmode: import", "\t\tsource = {0}", ""]
write(DEF / "tables" / "_Medidas.tmdl", "\n".join(out))

out = []
for ft, fc, tt, tc in RELS:
    out += [f"relationship {tag('rel', ft, fc, tt)}", f"\tfromColumn: {q(ft)}.{q(fc)}",
            f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
write(DEF / "relationships.tmdl", "\n".join(out))

write(DEF / "expressions.tmdl", f"""/// Carpeta de los CSV: URL de GitHub (por defecto) o carpeta local terminada en \\
expression 'Carpeta datos' = "{URL}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: {tag('param')}

	annotation PBI_ResultType = Text

/// Lee un CSV de la carpeta de datos (UTF-8, separado por coma, con encabezados)
expression LeerCSV =
		(archivo as text) as table =>
		let
		    Ruta = #"Carpeta datos",
		    Contenido =
		        if Text.StartsWith(Ruta, "http")
		        then Web.Contents(Ruta, [RelativePath = archivo])
		        else File.Contents(Ruta & archivo),
		    Csv = Csv.Document(Contenido, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
		    Encabezados = Table.PromoteHeaders(Csv, [PromoteAllScalars = true]),
		    // Celdas vacías -> null, para que la conversión de tipos no falle
		    Nulos = Table.ReplaceValue(Encabezados, "", null, Replacer.ReplaceValue, Table.ColumnNames(Encabezados))
		in
		    Nulos
	lineageTag: {tag('LeerCSV')}

	annotation PBI_ResultType = Function
""")
order = [n for n, t in TABLES.items() if not t[2]] + ["Carpeta datos", "LeerCSV"]
refs = "\n".join(f"ref table {q(n)}" for n in [*TABLES, "_Medidas"])
write(DEF / "model.tmdl", f"""model Model
	culture: es-AR
	defaultPowerBIDataSourceVersion: powerBI_V3
	sourceQueryCulture: es-AR
	dataAccessOptions
		legacyRedirects
		returnErrorValuesAsNull

annotation PBI_QueryOrder = {json.dumps(order, ensure_ascii=False)}

annotation __PBI_TimeIntelligenceEnabled = 0

annotation PBI_ProTooling = ["DevMode"]

{refs}
""")
write(DEF / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
write(SM / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
write(SM / ".platform", json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": NAME},
    "config": {"version": "2.0", "logicalId": tag("logical", "sm")}}, indent=2))
print(f"{len(TABLES) + 1} tablas, {len(MEASURES)} medidas, {len(RELS)} relaciones")
