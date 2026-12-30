# The same as "python start.py", with the names this launcher always had.
[CmdletBinding()]
param(
    [switch]$NoBrowser,
    [switch]$SkipInstall,
    [switch]$ApiOnly,
    [switch]$WebOnly,
    [switch]$Production,
    [switch]$WithCompanion
)

$Python = Get-Command python, py -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $Python) {
    throw "Python 3.11 ou mais novo nao encontrado: https://www.python.org/downloads/"
}
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Options = @()
if ($NoBrowser) { $Options += "--no-browser" }
if ($SkipInstall) { $Options += "--skip-install" }
if ($ApiOnly) { $Options += "--api-only" }
if ($WebOnly) { $Options += "--web-only" }
if (-not $Production) { $Options += "--dev" }
if (-not $WithCompanion) { $Options += "--no-companion" }
& $Python.Source (Join-Path $Root "start.py") @Options
exit $LASTEXITCODE
