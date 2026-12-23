# Métricas

Definición de las métricas del tablero. Los valores esperados están en
[`valores_referencia.md`](valores_referencia.md).

## Reglas comunes

- **Sesión:** una sala, desde que se abre hasta que se cierra. **Grupal** si llegó a tener dos o más usuarios a la vez.
- **Conexión:** un usuario dentro de una sesión. Si vuelve después de un corte de 10 segundos o más, cuenta como otra conexión.
- **Período:** se aplica a la fecha de inicio de la sesión.
- **Concurrencia:** es el máximo de cada hora.
  No responde al filtro de duración de la sesión.

## Definiciones

| Métrica | Definición |
| --- | --- |
| Sesiones | Cantidad de sesiones con al menos un usuario |
| Conexiones | Cantidad de conexiones de usuarios |
| Horas vistas | Suma de la duración de todas las conexiones |
| Pico de usuarios | Máximo de usuarios conectados a la vez |
| Pico de sesiones | Máximo de sesiones abiertas a la vez |
| Duración media de sesión | Promedio de fin − inicio de la sesión, en minutos |
| Permanencia media | Promedio de salida − ingreso de cada conexión, en minutos |
| % Sesiones breves | Sesiones de menos de 1 minuto ÷ sesiones |
| Conexiones por sesión | Conexiones ÷ sesiones |
| Sesiones grupales | Sesiones que llegaron a tener dos o más usuarios a la vez |
| % Sesiones grupales | Sesiones grupales ÷ sesiones |
| % Conexiones en grupo | Conexiones en sesiones grupales ÷ conexiones |
| Tiempo adicional % | (Tiempo de los usuarios − tiempo de las sesiones) ÷ tiempo de las sesiones; mínimo 0. Es lo que se mira de más por compartir la sala |
| Espera del primer invitado | Promedio, en sesiones grupales, de los minutos entre la apertura de la sala y el primer ingreso posterior |

## Lectura

La mayoría de las sesiones dura menos de un minuto, por lo que los promedios cambian mucho según se las incluya
o no. El filtro **Duración de la sesión** permite ver ambos casos.
