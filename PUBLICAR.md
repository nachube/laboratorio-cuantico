# Cómo se publica un hallazgo

Destino: repositorio público en GitHub + archivo permanente en **Zenodo** (CERN), que le da a
cada publicación un **DOI** citable. Es donde los científicos buscan y citan código y datos.
No se envía nada a revistas ni a arXiv de forma automática: eso lo decide I.J.R..

## 1. ¿Qué califica como hallazgo?
Cada hallazgo declara su **tipo**, con honestidad:
- `reproducción` — confirma un resultado conocido con nuestro simulador (útil, no novedoso).
- `nota técnica` — una mejora de método/herramienta, un dato de rendimiento, un error encontrado.
- `resultado nuevo` — algo que no encontramos publicado. Requiere búsqueda de trabajo previo
  documentada (arXiv, Google Scholar, Error Correction Zoo) en la sección "Trabajo previo".

## 2. Requisitos (sin esto no se publica)
1. **Reproducible**: semillas fijas, chip en YAML, y un único comando en `reproducir.txt`.
2. **Barras de error**: todo número estimado lleva intervalo de confianza 95 %
   (`Resultado.intervalo_ronda()`).
3. **Re-ejecutado por un agente distinto** del que lo produjo, o al menos re-ejecutado desde
   cero, con resultados dentro del intervalo.
4. **Limitaciones** escritas: qué no modela el simulador (p. ej. crosstalk, leakage).
5. **Tests verdes**: `.\lab.ps1 -m pytest tests -q`.
6. **Aprobación humana**: línea `Aprobado por: I.J.R. — AAAA-MM-DD` en el README del hallazgo.
   Ningún agente escribe esa línea: la escribe I.J.R. o la dicta explícitamente en el chat.
   Esa aprobación es un PERMISO para publicar, no un aval científico.
7. **Atribución (D11)**: el hallazgo dice quién lo hizo de verdad — "Elaborado por: <IA>" — y
   nombra a I.J.R. como operador del proyecto (presta cómputo, cuentas y uso de IA; no es
   científico ni responde por el contenido). El disclaimer de la plantilla es OBLIGATORIO y va
   arriba de todo. Además, declaración de IA al final: qué agentes intervinieron y en qué.

## 3. Estructura
```
hallazgos/AAAA-MM-DD-slug/
  README.md        ← copiado de hallazgos/PLANTILLA.md
  reproducir.txt   ← un comando, desde la raíz del proyecto
  datos/*.csv      ← números crudos (al menos uno)
  figuras/*.png    ← gráficos (mirados por el agente antes de publicar)
```

## 4. Publicar
```powershell
.\lab.ps1 -m herramientas.publicar hallazgos\AAAA-MM-DD-slug --simulacro  # chequea todo
.\lab.ps1 -m herramientas.publicar hallazgos\AAAA-MM-DD-slug              # publica
```
El script valida, busca secretos, commitea, sube a GitHub y crea un *release*; Zenodo archiva
el release y asigna el DOI solo (integración GitHub ↔ Zenodo activada una vez por I.J.R.).

## 5. Licencias
Código: MIT. Hallazgos (texto, datos y figuras): CC BY 4.0.
