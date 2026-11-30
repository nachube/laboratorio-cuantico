# Ejecuta Python del laboratorio con su entorno propio.
# El entorno vive FUERA de la carpeta del proyecto (que se sincroniza con Google Drive)
# para no subir ~10.000 archivos de librerías. Si no existe, lo crea e instala requirements.
# Uso:  .\lab.ps1 -m pytest tests -q      |   .\lab.ps1 -m experimentos.umbral
$venv = Join-Path $env:USERPROFILE ".venvs\laboratorio-cuantico"
$py = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Creando entorno en $venv ..."
    python -m venv $venv
    & $py -m pip install -q --upgrade pip
    & $py -m pip install -q -r (Join-Path $PSScriptRoot "requirements.txt")
}
$env:PYTHONUTF8 = "1"   # evita errores con acentos y símbolos (✓ →) en la consola de Windows
Push-Location $PSScriptRoot
try { & $py @args; exit $LASTEXITCODE } finally { Pop-Location }
