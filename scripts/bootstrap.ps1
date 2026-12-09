$ErrorActionPreference = "Stop"
Write-Host "Bootstrapping Dubai BizNavigator development environment..."
uv sync --directory apps\backend --python 3.12
Push-Location apps\frontend
try {
    npm install
} finally {
    Pop-Location
}
Write-Host "Foundation setup complete."
