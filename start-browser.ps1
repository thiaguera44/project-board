$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$frontendUrl = 'http://127.0.0.1:5173/'
$backendUrl = 'http://127.0.0.1:8000/docs'

function Test-ServiceReady([string]$Url) {
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch { return $false }
}

try {
    $python = Join-Path $projectRoot 'backend/.venv/Scripts/python.exe'
    $frontend = Join-Path $projectRoot 'frontend'
    $vite = Join-Path $frontend 'node_modules/vite/bin/vite.js'
    if (!(Test-Path -LiteralPath $python)) { throw 'Python do projeto não encontrado em backend/.venv.' }
    if (!(Test-Path -LiteralPath $vite)) { throw 'Dependências não encontradas. Execute npm ci na pasta frontend.' }
    $node = (Get-Command node -ErrorAction Stop).Source

    if (!(Test-ServiceReady $backendUrl)) {
        Start-Process -FilePath $python -ArgumentList '-m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000' -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $env:TEMP 'project-board-api.log') -RedirectStandardError (Join-Path $env:TEMP 'project-board-api-error.log')
    }
    if (!(Test-ServiceReady $frontendUrl)) {
        Start-Process -FilePath $node -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort' -WorkingDirectory $frontend -WindowStyle Hidden -RedirectStandardOutput (Join-Path $env:TEMP 'project-board-web.log') -RedirectStandardError (Join-Path $env:TEMP 'project-board-web-error.log')
    }
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if ((Test-ServiceReady $backendUrl) -and (Test-ServiceReady $frontendUrl)) { $ready = $true; break }
        Start-Sleep -Milliseconds 500
    }
    if (!$ready) { throw "Os serviços não responderam. Consulte os arquivos project-board-*-error.log em $env:TEMP." }
    Start-Process $frontendUrl
    Write-Host 'Project Board iniciado no navegador.'
} catch {
    Write-Host "Não foi possível iniciar o Project Board: $($_.Exception.Message)" -ForegroundColor Red
    Read-Host 'Pressione Enter para fechar'
    exit 1
}
