# Registro de decisiones (append-only)

Formato: `## D<nn> — <fecha> — <agente>` + qué se decidió y por qué.

## D01 — 2026-09-26 — claude
Nivel 3 usa el surface code rotado que genera Stim (`surface_code:rotated_memory_z`) con
decodificador PyMatching. Motivo: estándar de la industria, simulación eficiente (stabilizer)
que escala a miles de qubits.

## D02 — 2026-09-26 — claude
Modelo de ruido del chip (nivel 3) = 4 tasas de Stim: `error_2q` (tras cada compuerta),
`error_medicion`, `error_reset`, y error en reposo por ronda derivado de T1/T2 y la duración
de la ronda (aproximación de Pauli twirling). Es ruido independiente: no modela crosstalk (T07).

## D03 — 2026-09-26 — claude
Qubits físicos por qubit lógico = 2d² − 1 (datos + ancillas del surface code rotado).
Objetivo de error lógico por defecto: 1e-12 por ronda.

## D04 — 2026-11-29 — claude
IBM Quantum prohibido (orden de I.J.R.: "tenés prohibido usar nada si pasó ese trial"; el trial
venció ~26/10/2026 y nunca se cargó la clave). Se borra el `.env` de IBM. Sólo simulación local.

## D05 — 2026-11-29 — claude
Publicación de hallazgos: repo público en GitHub + DOI por release vía Zenodo. Requisitos en
`PUBLICAR.md`; aprobación humana obligatoria; las IA no figuran como autoras (se declaran).
Código MIT, hallazgos CC BY 4.0. Herramienta: `herramientas/publicar.py` (con `--simulacro`).

## D06 — 2026-11-29 — claude
Todo número publicado lleva intervalo de confianza 95 % (Wilson): `Resultado.intervalo_ronda()`.

## D07 — 2026-11-29 — claude
El entorno Python vive fuera del proyecto (la carpeta se sincroniza con Google Drive):
`%USERPROFILE%\.venvs\laboratorio-cuantico`. Todo se corre con `.\lab.ps1`, que lo crea si falta.

## D08 — 2026-11-29 — claude
A pedido de I.J.R., el mail no aparece en el repo público: `user.email` local = dirección noreply
de GitHub (262198894+nachube@users.noreply.github.com). Se reescribieron los 3 primeros commits
y se hizo un único force-push autorizado. La regla "nunca push --force" sigue vigente.

## D09 — 2026-11-29 — claude
Hardware real: Quantum Inspire (QuTech/TU Delft), cuenta de I.J.R. creada con GitHub y condiciones
aceptadas con su OK. Gratis para uso no comercial/científico; sin tarjeta. Acceso sólo vía
`herramientas/qi_run.py` (emulador por defecto, `--hardware` explícito, tope 4096 shots, registro).
Prueba de conexión en Tuna-17 (job 1774114), estado de Bell 1024 shots: 00=505, 11=481, 01=22,
10=16 → 96,3 % de resultados correctos (incluye errores de compuerta y de lectura).

## D10 — 2026-11-30 — claude
Regla de método: ningún procedimiento de ajuste/estimación se aplica a datos reales sin antes
pasar un CONTROL sobre datos sintéticos de verdad conocida (mismo tamaño y tasa de ruido).
Motivo: el ajuste de DEM de a pares (T09 paso 5a) dio una brecha "real vs modelo" que el
control mostró sesgada en +24 % a +50 %; sin el control se habría reportado un resultado falso.

## D11 — 2026-11-30 — claude (a pedido de I.J.R.; reemplaza la parte de autoría de D05)
Atribución: I.J.R. no es científico y no responde por el contenido; presta cómputo, cuentas y
uso de IA, decide el rumbo y autoriza qué se publica. Por eso:
- cada hallazgo dice "Elaborado por: <IA>" y "Operador del proyecto: I.J.R. I.J.R.", con el
  disclaimer de la plantilla arriba de todo (obligatorio; `publicar.py` lo exige);
- "Aprobado por: I.J.R." es un permiso para publicar, no un aval científico;
- metadatos: creador = "Laboratorio Cuántico Virtual (AI-operated project)"; Claude figura como
  colaborador "Other" y I.J.R. como "Sponsor" (.zenodo.json); CITATION.cff lo refleja;
- se aclara que las empresas que hacen las IA no participan ni avalan.
Si Grok o ChatGPT producen un hallazgo, ponen su propio nombre en "Elaborado por".


## D12 — 2026-11-30 — claude (a pedido de I.J.R.; ajusta D11)
En todo texto público (hallazgos, README, metadatos, licencia) el operador figura como
"I.J.R.", no con nombre y apellido. La línea de aprobación es `Aprobado por: I.J.R. — AAAA-MM-DD`
(el publicador sigue aceptando la forma vieja). Los archivos internos de coordinación pueden
seguir diciendo "I.J.R.".


## D13 — 2026-11-30 — claude (a pedido de I.J.R.: "la privacidad es fundamental")
Limpieza de datos personales del repo público. Se reescribió TODO el historial con
`git filter-repo` (nombre y apellido → "I.J.R.", usuario de Windows en rutas → "usuario",
empresa → eliminada, autor de los commits → "I.J.R.") y se hizo `push --force` de `main` y del
tag del primer hallazgo: excepción única a la regla de AGENTS.md §6, autorizada por el operador.
Consecuencias para los agentes:
- quien tenga un clon viejo debe volver a clonar (o `git fetch` + `git reset --hard origin/main`);
- reglas permanentes en AGENTS.md §6 (privacidad); `herramientas/qi_run.py` ya registra rutas
  relativas y `qlab/willow.py` busca el dataset en la carpeta personal (`WILLOW_DATOS` para cambiarla);
- lo que NO se pudo limpiar desde acá: el archivo ya depositado en Zenodo (DOI
  10.5281/zenodo.24691312) es una copia del repo de ese momento y es inmutable; el usuario de
  GitHub sigue en la URL; GitHub puede conservar un tiempo los commits viejos sin referencia.

Agregado a D13 (2026-11-30, 18:50): por orden del operador se ELIMINÓ el registro de Zenodo 10.5281/zenodo.24691312 (motivo: datos personales; queda una lápida sin datos del operador). La primera nota sigue disponible en el archivo del DOI 10.5281/zenodo.24697555. Se envió un ticket a GitHub Support para purgar los commits viejos sin referencia; el operador decidió dejar el repo público mientras tanto.
