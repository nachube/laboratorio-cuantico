# Protocolo de trabajo multi-agente — Laboratorio Cuántico

Este archivo es la regla común para **Claude, Grok y ChatGPT/Codex**. Todo agente lo lee
completo antes de tocar nada. I.J.R. (el humano) tiene la última palabra.

## 1. Al empezar una sesión
1. Leer `memoria/ESTADO.md` (qué hay, qué está en curso, quién tiene qué).
2. Leer las últimas entradas de `memoria/DECISIONES.md`.
3. Mirar `memoria/locks/`: si un archivo o tarea está bloqueado por otro agente, **no tocarlo**.

## 2. Tomar una tarea (evita pisarse)
1. Elegir una tarea libre del tablero en `ESTADO.md`.
2. Crear `memoria/locks/<id-tarea>.md` con: agente, fecha/hora, archivos que va a tocar.
   - Si el lock ya existe y tiene **menos de 24 h**, la tarea está tomada: elegir otra.
   - Si tiene más de 24 h, se considera abandonado: anotarlo en tu bitácora y tomarlo.
3. Cambiar en `ESTADO.md` solo la fila de esa tarea (dueño + estado `en curso`).

## 3. Mientras trabajás
- Tocar **solo** los archivos declarados en tu lock. Si necesitás otro, ampliá el lock primero.
- Anotar avances en **tu propia bitácora**: `memoria/bitacoras/<agente>.md`
  (`claude.md`, `grok.md`, `chatgpt.md`). Nunca escribir en la bitácora de otro.
- Correr los tests (`.\lab.ps1 -m pytest tests -q`) antes de dar algo por terminado.

## 4. Al terminar
1. Actualizar tu fila en `ESTADO.md` (estado `hecho` + una línea de resultado).
2. Si tomaste una decisión que afecta a los demás (formato, arquitectura, supuesto físico),
   **agregarla al final** de `DECISIONES.md`. Es append-only: no se editan entradas viejas;
   para revertir, se agrega una nueva que la reemplace.
3. Borrar tu lock.

## 5. Reglas de archivos compartidos
| Archivo | Quién escribe | Cómo |
|---|---|---|
| `memoria/ESTADO.md` | todos | solo la fila propia / la tarea tomada |
| `memoria/DECISIONES.md` | todos | solo agregar al final |
| `memoria/bitacoras/<agente>.md` | solo ese agente | libre |
| `memoria/locks/*.md` | el dueño del lock | crear / borrar |
| código (`qlab/`, `experimentos/`, `chips/`, `tests/`) | quien tenga el lock | — |

## 6. Convenciones técnicas
- Python 3.10+, dependencias en `requirements.txt`. Código comentado en español.
- En Windows correr todo con `.\lab.ps1` (entorno propio fuera de Google Drive, se crea solo):
  `.\lab.ps1 -m pytest tests -q`. No crear `.venv` dentro del proyecto.
- Git: un commit por tarea terminada, mensaje `T<nn>: <qué>` + agente. Nunca `push --force`
  (única excepción: limpieza de datos personales pedida por el operador, ver D13).
- **Privacidad (D13):** el repo es público. En ningún archivo, mensaje de commit ni autor de
  commit van el nombre real del operador (siempre "I.J.R."), su empresa, su ciudad, su correo,
  su usuario de Windows ni rutas absolutas de su PC (usar rutas relativas o `%USERPROFILE%`).
  `git config user.name` de este repo debe ser `I.J.R.`. Antes de cada push:
  `git grep -I -i -E "<nombre>|<apellido>|<usuario>"` debe dar vacío.
- Parámetros físicos de un chip: siempre en `chips/*.yaml`, nunca hardcodeados.
- Resultados (CSV, PNG) van a `resultados/`, con nombre `<experimento>_<chip>.<ext>`.
- Mirar los gráficos generados, no sólo los números: si no coinciden, gana la imagen.

## 7. Publicación de hallazgos
Seguir `PUBLICAR.md` al pie de la letra. Ningún agente publica sin la línea
`Aprobado por: I.J.R. — AAAA-MM-DD`, y ningún agente escribe esa línea por su cuenta.

## 8. Prohibiciones (no negociables)
- **Nada que cueste plata.** Prohibido usar IBM Quantum o cualquier hardware/servicio pago.
  El trial de IBM venció (oct 2026): no usar su API, no reactivar, no "Upgrade".
- No crear cuentas, no aceptar términos, no ingresar tarjetas ni contraseñas en nombre de I.J.R..
- No guardar claves en archivos versionados (`.env` está en `.gitignore`).

## 9. Hardware real: Quantum Inspire (QuTech, TU Delft) — gratis, no comercial
- Única vía permitida: `.\lab.ps1 -m herramientas.qi_run <circuito.cq> [--hardware tuna-17] --agente <vos>`.
  Sin `--hardware` corre en el emulador (probar SIEMPRE ahí primero).
- Tope 4096 shots por trabajo; cada uso queda en `memoria/uso_hardware.md`.
- Sólo para este proyecto científico: nada comercial ni laboral (condición de uso de QuTech).
- Todo lo que se sube a QI queda abierto para QuTech: nunca subir datos privados.
- Si `qi` pide login de nuevo, avisar a I.J.R. (la sesión es suya; no reintentar a ciegas).

## 10. Consultar al otro motor (puente Codex-Claude)
El puente vive FUERA de este repo, en la PC del operador, dentro de `%USERPROFILE%\Documents\ChatGPT\`
(buscar ahí la carpeta que contiene `consulta_sin_mcp.py`; no escribir su ruta completa en este
repo público: ver la regla de privacidad de §6). Leer su README.md: límites, uso de solo lectura,
el agente que consulta conduce el intercambio.
- Codex corre en modo solo lectura y en esta PC NO logra leer los archivos del repo: pegar en el
  prompt el contenido que tiene que revisar (nota, script, tablas), no rutas.
- Dejar en la bitácora qué propuso cada motor, qué se aceptó y por qué.
- Si tenés las herramientas MCP `consulta_codex` / `consulta_claude`, usalas.
- Si no las ves (p. ej. un chat de Claude en la nube que llega a la PC por el enlace de
  escritorio), NO uses `codex exec` suelto: usá el mismo puente por línea de comandos, así queda
  en su historial y respeta sus límites:
  `python "<carpeta del puente>\consulta_sin_mcp.py" consult codex <prompt.md> --workspace <repo>`
  y después `... result codex <id>` cada 10-30 s; para seguir la charla, `--conversacion <id>`.
