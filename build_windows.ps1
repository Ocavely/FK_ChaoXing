$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

python -m pip install --upgrade pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --windowed `
  --name ChaoxingSolo `
  --add-data "resource;resource" `
  --add-data "solo_config_template.ini;." `
  --hidden-import tkinter `
  --exclude-module flask `
  --exclude-module webapp `
  solo.py

Write-Host "Single-user executable: $root\dist\ChaoxingSolo.exe"
