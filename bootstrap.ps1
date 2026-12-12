# AI-1.0.0 bootstrap: silently installs Python 3.12 and Ollama, no browser needed.
# Exit 0 = ready. Any other code = something failed; INSTALL.bat reports it.

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$PythonUrl = "https://www.python.org/ftp/python/3.12.8/amd64/python-3.12.8-amd64.exe"
$OllamaUrl = "https://ollama.com/download/OllamaSetup.exe"
$TempDir = Join-Path $env:TEMP "ai100-bootstrap"
New-Item -ItemType Directory -Force -Path $TempDir | Out-Null

$PyExe = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
$OllamaExe = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"

function Test-Command($Name) {
    return $null -ne (Get-Command $Name -ErrorAction SilentlyContinue)
}

function Save-WithRetry($Url, $Dest) {
    for ($i = 1; $i -le 3; $i++) {
        try {
            Write-Host "Downloading $Url (attempt $i of 3)..."
            Invoke-WebRequest -Uri $Url -OutFile $Dest -UseBasicParsing
            return $true
        } catch {
            Write-Host "Download failed: $($_.Exception.Message)"
            Start-Sleep -Seconds 3
        }
    }
    return $false
}

if (-not (Test-Command "python") -and -not (Test-Path $PyExe)) {
    $PyInst = Join-Path $TempDir "python-3.12.8-amd64.exe"
    if (-not (Save-WithRetry $PythonUrl $PyInst)) { exit 10 }
    Write-Host "Installing Python 3.12 (this can take a few minutes)..."
    $p = Start-Process -FilePath $PyInst -ArgumentList "/quiet", "InstallAllUsers=0", `
        "PrependPath=1", "Include_test=0" -Wait -PassThru
    if ($p.ExitCode -ne 0 -and $p.ExitCode -ne 3010) { exit 11 }
    $env:Path = "$env:LOCALAPPDATA\Programs\Python\Python312\Scripts;" + `
        "$env:LOCALAPPDATA\Programs\Python\Python312;" + $env:Path
} else {
    Write-Host "Python already present."
}

if (-not (Test-Command "ollama") -and -not (Test-Path $OllamaExe)) {
    $OlInst = Join-Path $TempDir "OllamaSetup.exe"
    if (-not (Save-WithRetry $OllamaUrl $OlInst)) { exit 20 }
    Write-Host "Installing Ollama (this can take a few minutes)..."
    $p = Start-Process -FilePath $OlInst -ArgumentList "/silent" -Wait -PassThru
    if ($p.ExitCode -ne 0 -and $p.ExitCode -ne 3010) { exit 21 }
    $env:Path = "$env:LOCALAPPDATA\Programs\Ollama;" + $env:Path
} else {
    Write-Host "Ollama already present."
}

Write-Host "Bootstrap complete."
exit 0
