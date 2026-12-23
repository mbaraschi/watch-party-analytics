# Diccionario de datos

Las horas son las del reporte original, desplazadas por la anonimización.

## `sesiones.csv`

| Columna | Descripción |
| --- | --- |
| `ID_Sesion` | Identificador de la sesión |
| `Cliente` | Cliente de la plataforma (nombre de fantasía) |
| `Inicio`, `Fin` | Apertura y cierre de la sala |
| `Max_Usuarios` | Máximo de usuarios a la vez, según la plataforma |
| `Anfitriones` | Usuarios que ingresaron en el mismo segundo en que se abrió la sala |
| `Duracion_s` | Duración en segundos |
| `Primer_Invitado_s` | Segundos hasta el primer ingreso posterior a la apertura. Vacío si no hubo |

## `conexiones.csv`

| Columna | Descripción |
| --- | --- |
| `ID_Conexion` | Identificador de la conexión. Si se unieron varias, el de la primera |
| `ID_Sesion` | Sesión a la que pertenece |
| `Usuario` | Alias del usuario. `Guest` es el nombre por defecto y lo comparten muchas personas |
| `Ingreso`, `Salida` | Momento en que el usuario entra y sale |
| `Duracion_s` | Duración en segundos |

## `concurrencia.csv`

| Columna | Descripción |
| --- | --- |
| `Cliente` | Cliente de la plataforma |
| `Fecha`, `Hora` | Día y hora (0 a 23) |
| `Pico_Sesiones` | Máximo de sesiones abiertas a la vez durante esa hora |
| `Pico_Usuarios` | Máximo de usuarios conectados a la vez durante esa hora |

## `crudos/report_*.csv`

Formato original de exportación, con una fila por usuario conectado a una sesión: `Session uid`, `Session name`,
`Start time`, `End time`, `Session duration`, `Max users`, `Part id`, `Part name`, `Joined`, `Left` y `Duration`.

## Calidad de datos

- **Usuarios sin identificar:** cuando el nombre es `Guest` no se puede distinguir a una persona de otra, por lo que
  la unión de reconexiones es aproximada.
- **Máximo de usuarios:** lo informa la plataforma y puede diferir de la cantidad de conexiones, porque una persona
  puede entrar varias veces.
