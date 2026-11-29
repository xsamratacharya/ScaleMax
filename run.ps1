param(
    [switch]$SetupOnly,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$versionCheck = "import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 13)))"
function Test-Python($command, [string[]]$prefix) {
    $ErrorActionPreference = 'Continue'
    & $command @prefix -c $versionCheck 2>$null
    return $LASTEXITCODE -eq 0
}
$scalePython = $null
$scalePythonArgs = @()
$scalePythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
if ($scalePythonCommand -and $scalePythonCommand.Source -notlike '*\WindowsApps\*') {
    if (Test-Python $scalePythonCommand.Source) { $scalePython = $scalePythonCommand.Source }
}
if (!$scalePython) {
    $scaleLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($scaleLauncher) {
        foreach ($scaleVersion in @('-3.12', '-3.11', '-3.13', '-3.10')) {
            if (Test-Python $scaleLauncher.Source @($scaleVersion)) {
                $scalePython = $scaleLauncher.Source
                $scalePythonArgs = @($scaleVersion)
                break
            }
        }
    }
}
if (!$scalePython) {
    Write-Error 'ScaleMax needs Python 3.10 to 3.13. Run ScaleMax-Setup.bat to install it, or install Python 3.12 and try again.'
}
& $scalePython @scalePythonArgs bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($SetupOnly) { exit 0 }

$scaleBin = Join-Path $PSScriptRoot '.venv\Scripts'
$env:PATH = "$scaleBin;$env:PATH"
if (-not $env:SCALEMAX_PORT -and $env:NEONCLIPPING_PORT) { $env:SCALEMAX_PORT = $env:NEONCLIPPING_PORT }
if (-not $env:SCALEMAX_PORT) {
    $port = 8770
    if (Get-NetTCPConnection -LocalPort 8770 -State Listen -ErrorAction SilentlyContinue) { $port = 8771 }
    $env:SCALEMAX_PORT = "$port"
}
$url = "http://127.0.0.1:$env:SCALEMAX_PORT"
Write-Host "Open ScaleMax at $url"
if (!$NoBrowser -and $env:SCALEMAX_NO_BROWSER -ne '1') { Start-Process $url }
& (Join-Path $scaleBin 'python.exe') app.py
exit $LASTEXITCODE
