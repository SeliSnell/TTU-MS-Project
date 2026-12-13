$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
    $checks = @(
        [pscustomobject]@{ Name = "Django system check"; Args = @("exec", "-T", "backend", "python", "manage.py", "check") },
        [pscustomobject]@{ Name = "Migration consistency"; Args = @("exec", "-T", "backend", "python", "manage.py", "makemigrations", "--check", "--dry-run") },
        [pscustomobject]@{ Name = "Backend API tests"; Args = @("exec", "-T", "backend", "python", "manage.py", "test") },
        [pscustomobject]@{ Name = "Frontend clean build"; Args = @("run", "--rm", "--no-deps", "frontend-build", "sh", "-c", "npm ci && npm run build") }
    )

    foreach ($check in $checks) {
        Write-Host "`n== $($check.Name) =="
        $dockerArgs = $check.Args
        & docker compose @dockerArgs
        if ($LASTEXITCODE -ne 0) {
            throw "$($check.Name) failed with exit code $LASTEXITCODE."
        }
    }

    Write-Host "`nAll validation steps passed."
}
finally {
    Pop-Location
}
