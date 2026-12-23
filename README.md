# Uso de una plataforma de watch party (datos anonimizados)

Limpieza, modelo de datos y tablero de Power BI sobre el uso de una plataforma de **watch party**:
salas donde varias personas miran el mismo video a la vez y conversan entre ellas. Los datos provienen del
reporte de uso de un cliente, anonimizado y alterado para publicarlo como proyecto de portfolio.

> **English summary.** Anonymized usage data from a watch-party platform, where people join a room to watch
> the same video together. Python scripts clean the raw export (joining dropped connections and calculating
> hourly concurrency) and feed a Power BI model with 15 DAX measures and 3 report pages. It asks how
> much more people watch when they watch with others. The client and user names are fictional; dates, durations
> and volumes were altered (see *Anonimización*). Labels are in Spanish.

**[Ver el tablero interactivo en la web](https://mbaraschi.github.io/watch-party-analytics/)** (español e inglés)

## Preguntas que responde

- ¿Cuántas sesiones hay, cuánto duran y cuántas se abandonan antes del primer minuto?
- ¿Qué parte del uso es realmente en grupo?
- ¿Cuánto tiempo adicional de visualización generan las salas compartidas?
- ¿Cuánto tarda en llegar el primer invitado?
- ¿En qué días y horarios se concentra la actividad, y cuál es el pico de usuarios a la vez?

## Resultados

- **La mayoría de las sesiones son muy breves:** el 76 % dura menos de un minuto.
- **En grupo se permanece más tiempo:** las sesiones de dos personas duran 6,2 minutos en promedio, contra
  1,4 minutos cuando alguien mira solo.
- **Ver en grupo es poco frecuente:** solo el 2,6 % de las sesiones llega a tener dos o más personas a la vez.

Son resultados de los datos alterados de este ejemplo, no de la plataforma real. Tampoco prueban que mirar en grupo
haga que la gente se quede más: una sesión larga también da más tiempo para que se sumen otros.

## Datos (`datos/`)

Archivos CSV en UTF-8, separados por coma, con fechas `AAAA-MM-DD HH:MM:SS`.

| Archivo | Una fila por | Filas | Clave |
| --- | --- | ---: | --- |
| `crudos/report_*.csv` | Usuario conectado a una sesión, tal como lo exporta la plataforma | 38.972 | – |
| `sesiones.csv` | Sesión (sala abierta) | 36.724 | `ID_Sesion` |
| `conexiones.csv` | Conexión de un usuario, con los cortes breves ya unidos | 38.238 | `ID_Conexion` |
| `concurrencia.csv` | Cliente y hora con actividad | 686 | `Cliente` + `Fecha` + `Hora` |

El detalle de cada columna está en [`docs/diccionario_de_datos.md`](docs/diccionario_de_datos.md) y la
definición de cada métrica en [`docs/metricas.md`](docs/metricas.md).

## Limpieza

[`scripts/limpiar_reportes.py`](scripts/limpiar_reportes.py) convierte el reporte crudo en las tres tablas:

- **Reconexiones:** si un usuario se desconecta y vuelve en menos de 10 segundos, cuenta como una sola conexión.
- **Anfitrión e invitados:** es anfitrión quien ingresa en el mismo segundo en que se abre la sala. Con eso se
  calcula cuánto tarda en llegar el primer invitado.
- **Concurrencia:** se reconstruye a partir de los ingresos y salidas para obtener el pico de cada hora.
- **Descartes:** se excluyen las sesiones que nunca tuvieron usuarios.

## Modelo de datos

```mermaid
erDiagram
    DIM_CLIENTE ||--o{ FACT_SESIONES : ""
    DIM_FECHA ||--o{ FACT_SESIONES : ""
    FACT_SESIONES ||--o{ FACT_CONEXIONES : "tiene"
    DIM_CLIENTE ||--o{ FACT_CONCURRENCIA : ""
    DIM_FECHA ||--o{ FACT_CONCURRENCIA : ""
```

## Power BI (`powerbi/`)

Abrir `powerbi/Watch Party.pbip` con Power BI Desktop y actualizar. El modelo lee los CSV directamente desde
este repositorio (parámetro `Carpeta datos`, que también acepta una carpeta local terminada en `\`).

| Página | Contenido |
| --- | --- |
| Resumen | Volumen, duración de las sesiones y resultados por mes |
| Evolución | Sesiones y pico de usuarios por día; distribución por hora y por día de la semana |
| Ver en grupo | Resultados según el tamaño de la sala y tiempo adicional de visualización |

**Evolución**

![Página Evolución: sesiones y pico de usuarios por día, por hora y por día de la semana](docs/img/evolucion.png)

**Ver en grupo**

![Página Ver en grupo: resultados según el tamaño de la sala](docs/img/ver_en_grupo.png)

- **Verificación:** [`docs/valores_referencia.md`](docs/valores_referencia.md) tiene los valores esperados,
  calculados con pandas de forma independiente de Power BI.
- **Generado con código:** `scripts/build_model.py` y `scripts/build_report.py` generan el proyecto completo.

## Versión web (`docs/index.html`)

El mismo contenido en una página que se abre en cualquier navegador, publicada con GitHub Pages. La genera
`scripts/build_web.py` a partir de las tablas limpias, resumidas por día, hora, tamaño de sala y duración.

## Anonimización

**Ninguna cifra de este repositorio representa valores reales de la plataforma ni de su cliente.**

- **Cliente:** reemplazado por un nombre de fantasía. Cualquier parecido con una empresa real es casual.
- **Usuarios:** nombres reemplazados por alias genéricos (`Guest`, `Viewer 0001`).
- **Identificadores:** sesiones, salas y conexiones tienen identificadores nuevos generados al azar.
- **Fechas:** desplazadas por un mismo intervalo, conservando el día de la semana.
- **Cifras:** las duraciones y la cantidad de sesiones se alteraron con factores no publicados,
  con variaciones al azar por sesión y por día.
- **Se conservan:** la estructura del reporte y las relaciones entre sesiones y usuarios.

## Estructura del repositorio

```
datos/        reporte crudo anonimizado y tablas limpias (CSV)
docs/         versión web del tablero, diccionario de datos, métricas y valores de referencia
scripts/      limpieza, cálculo de referencia y generadores del proyecto Power BI y de la versión web (Python)
powerbi/      proyecto Power BI (PBIP): modelo, 15 medidas DAX y 3 páginas
```

Para regenerar las tablas y los valores de referencia:

```
python scripts/limpiar_reportes.py datos
python scripts/metricas_ref.py datos docs/valores_referencia.md
python scripts/build_web.py datos docs/index.html
```
