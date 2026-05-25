param(
    [string]$PythonExe = ".\.venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"

if (!(Test-Path $PythonExe)) {
    throw "Python do ambiente virtual não encontrado em $PythonExe"
}

& $PythonExe -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onedir `
    --name "JF Gerenciador de Backup" `
    --add-data "data;data" `
    --add-data "logs;logs" `
    --add-data "scripts;scripts" `
    main.py

Write-Host "Build finalizado. Confira a pasta dist\\JF Gerenciador de Backup"
