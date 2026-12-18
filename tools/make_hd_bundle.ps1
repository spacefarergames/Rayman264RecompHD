param(
    [string]$GameDirectory,
    [string]$Destination = "$PSScriptRoot\..\out\Rayman2-HD-1.0",
    [string]$Upscayl = 'C:\Program Files\Upscayl\resources',
    [string]$PythonRuntime = "$PSScriptRoot\..\build\python-runtime"
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath "$Upscayl\bin\upscayl-bin.exe")) { throw 'Upscayl backend not found' }
if ($GameDirectory -and -not (Test-Path -LiteralPath "$GameDirectory\Rayman2Recompiled.exe")) { throw 'GameDirectory must contain the built game' }
New-Item -ItemType Directory -Force -Path "$Destination\tools", "$Destination\upscayl\bin", "$Destination\upscayl\models" | Out-Null
Copy-Item -LiteralPath "$PSScriptRoot\hd_textures.py" -Destination "$Destination\tools"
foreach ($backendFile in @('upscayl-bin.exe', 'vcomp140.dll')) {
    if (Test-Path -LiteralPath "$Upscayl\bin\$backendFile") {
        Copy-Item -LiteralPath "$Upscayl\bin\$backendFile" -Destination "$Destination\upscayl\bin"
    }
}
Copy-Item -Path "$Upscayl\models\upscayl-lite-4x.*" -Destination "$Destination\upscayl\models"
if ($GameDirectory) {
    Copy-Item -LiteralPath "$GameDirectory\Rayman2Recompiled.exe" -Destination $Destination -Force
    Copy-Item -Path "$GameDirectory\*.dll" -Destination $Destination -Force
    $assetRoot = if (Test-Path -LiteralPath "$GameDirectory\assets") { $GameDirectory } else { "$PSScriptRoot\.." }
    Copy-Item -LiteralPath "$assetRoot\assets" -Destination $Destination -Recurse -Force
    foreach ($file in @('recompcontrollerdb.txt', 'recomplauncher.json', 'LICENSE')) {
        Copy-Item -LiteralPath "$assetRoot\$file" -Destination $Destination -Force
    }
}
if (-not (Test-Path -LiteralPath "$PythonRuntime\python.exe")) {
    $archive = "$PSScriptRoot\..\build\python-3.12.10-embed-amd64.zip"
    New-Item -ItemType Directory -Force -Path (Split-Path $archive) | Out-Null
    Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $archive
    Expand-Archive -LiteralPath $archive -DestinationPath $PythonRuntime -Force
}
New-Item -ItemType Directory -Force -Path "$Destination\python" | Out-Null
Copy-Item -Path "$PythonRuntime\*" -Destination "$Destination\python" -Recurse -Force
@"
@echo off
cd /d "%~dp0"
if not exist "Rayman2Recompiled.exe" (
  echo Build the modified game and copy its release files into this folder first.
  pause
  exit /b 1
)
"%~dp0python\python.exe" "%~dp0tools\hd_textures.py" --root "%~dp0hd" --binary "%~dp0upscayl\bin\upscayl-bin.exe" --models "%~dp0upscayl\models" --model upscayl-lite-4x --game "%~dp0Rayman2Recompiled.exe" %*
if errorlevel 1 pause
"@ | Set-Content -LiteralPath "$Destination\Launch HD.cmd" -Encoding ascii
Copy-Item -LiteralPath "$PSScriptRoot\..\docs\hd-textures.md" -Destination "$Destination\HD-README.md"
Write-Output "HD bundle staged at $([IO.Path]::GetFullPath($Destination))"
