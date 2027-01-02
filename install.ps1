# install.ps1: everything the kit needs on a Windows PC that has nothing yet. Safe to run again: it only adds what is missing.
# usage: powershell -ExecutionPolicy Bypass -File install.ps1
# Installs (only when missing): Python 3.12 and ffmpeg through winget, the Python modules through pip. Then runs the tool check.
# The last lines say which Python command to use for every kit tool.
$ErrorActionPreference = 'Continue'
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') }
function Get-Pkg($id, $choco) {
    if (Have winget) { winget install -e --id $id --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Host }
    elseif (Have choco) { choco install $choco -y --no-progress | Out-Host }
    else { Write-Host "FAIL: neither winget nor choco on this PC. Install '$id' by hand, then run this again."; exit 1 }
    Refresh-Path
}
function Find-Py {   # a Python the sound library has builds for (3.10 to 3.13); 'python' can be the empty Microsoft Store stub, so it is run, not just looked up
    foreach ($c in @(@('py', '-3.12'), @('py', '-3.13'), @('py', '-3.11'), @('py', '-3.10'), @('python'))) {
        if (-not (Have $c[0])) { continue }
        $a = @($c | Select-Object -Skip 1)
        try { $v = & $c[0] @a -c "import sys; print(sys.version_info[0] * 100 + sys.version_info[1])" 2>$null } catch { $v = $null }
        if ($LASTEXITCODE -eq 0 -and $v -and [int]$v -ge 310 -and [int]$v -le 313) { return , $c }
    }
    return $null
}
$py = Find-Py
if (-not $py) { Write-Host 'Python 3.10-3.13 not found: installing Python 3.12'; Get-Pkg 'Python.Python.3.12' 'python312'; $py = Find-Py }
if (-not $py) { Write-Host 'FAIL: Python was installed but is not found yet. Close this window, open a new one and run install.ps1 again.'; exit 1 }
if (-not (Have ffmpeg) -or -not (Have ffprobe)) { Write-Host 'ffmpeg not found: installing'; Get-Pkg 'Gyan.FFmpeg' 'ffmpeg' }
$a = @($py | Select-Object -Skip 1)
& $py[0] @a -c "import librosa, PIL, numpy" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host 'Python modules missing: installing librosa, pillow, numpy (a few minutes)'; & $py[0] @a -m pip install --quiet --disable-pip-version-check librosa pillow numpy | Out-Host }
& $py[0] @a (Join-Path $PSScriptRoot 'kit\selftest.py') --tools
$rc = $LASTEXITCODE
Write-Host ('PYTHON: ' + ($py -join ' ') + '     <- use this command for every kit tool')
exit $rc
