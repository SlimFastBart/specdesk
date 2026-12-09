# Start the specdesk server; approved specs are written to -Project.
param(
    [string]$Project = (Get-Location).Path,
    [int]$Port = 8731
)

# The current directory stays as it is, so a relative -Project works and specdesk.db is made here.
# specdesk is not installed as a package, so PYTHONPATH points python at this repository.
$repo = Split-Path -Parent $PSScriptRoot
$before = $env:PYTHONPATH
$env:PYTHONPATH = $repo
try {
    uv run --project $repo python -m specdesk --project $Project --port $Port
}
finally {
    $env:PYTHONPATH = $before
}
