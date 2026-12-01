# Atualiza o Project Board: backup dos dados, testes, compilação do frontend e geração do .exe.
# Uso: clique duas vezes em atualizar-app.cmd (ou rode este script no PowerShell).
# O registro completo fica em atualizacao.log, na mesma pasta.
param([switch]$SemTestesDeInterface)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $root 'atualizacao.log'
Set-Content -Path $log -Value "Atualização iniciada em $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -Encoding UTF8

function Note([string]$text) { Write-Host $text; Add-Content -Path $log -Value $text -Encoding UTF8 }
function Fail([string]$text) { Note "RESULTADO: FALHA - $text"; exit 1 }
function Run([string]$title, [scriptblock]$command) {
    Note ""; Note "== $title"
    # Add-Content keeps the log in UTF-8 (Tee-Object would mix in UTF-16 on Windows PowerShell 5.1).
    & $command 2>&1 | ForEach-Object { $line = "$_"; Add-Content -Path $log -Value $line -Encoding UTF8; $line } | Out-Host
    if ($LASTEXITCODE -ne 0) { Fail "$title (código $LASTEXITCODE)" }
}

# 1. Ferramentas
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { Fail 'Ambiente Python não encontrado em backend\.venv.' }
$candidates = @(
    (Get-Command node.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1),
    (Join-Path $env:ProgramFiles 'nodejs\node.exe'),
    (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe')
) | Where-Object { $_ -and (Test-Path $_) }
$node = $candidates | Select-Object -First 1
if (-not $node) { Fail 'Node.js não encontrado.' }
Note "Python: $python"; Note "Node: $node"

# 2. O aplicativo precisa estar fechado para substituir o executável e migrar o banco.
$running = Get-Process -Name 'ProjectBoard' -ErrorAction SilentlyContinue
if ($running) { Fail 'O Project Board está aberto. Feche o aplicativo e execute a atualização novamente.' }

# 3. Cópia de segurança dos dados antes de qualquer mudança
$dataDir = Join-Path $env:LOCALAPPDATA 'Project Board'
if (Test-Path (Join-Path $dataDir 'project_board.db')) {
    $target = Join-Path $dataDir ("backup-antes-da-atualizacao\" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    Get-ChildItem -Path $dataDir -File -Filter 'project_board.db*' | Copy-Item -Destination $target
    if (Test-Path (Join-Path $dataDir 'attachments')) { Copy-Item -Path (Join-Path $dataDir 'attachments') -Destination $target -Recurse }
    Note "Backup dos dados: $target"
} else {
    Note "Banco de dados do aplicativo não encontrado em $dataDir (nada a copiar)."
}

# 4. Testes
Push-Location (Join-Path $root 'backend')
Run 'Testes do backend' { & $python -m unittest discover -s tests -p 'test_*.py' }
Pop-Location

Push-Location (Join-Path $root 'frontend')
Run 'Verificação de tipos (TypeScript)' { & $node 'node_modules\typescript\bin\tsc' --noEmit }
Run 'Preparação das regras do frontend' { & $node 'node_modules\typescript\bin\tsc' 'src\duration.ts' 'src\report.ts' 'src\deadlines.ts' 'src\calendar.ts' 'src\taskFilters.ts' 'src\calendarPlanning.ts' --target ES2022 --module ES2022 --skipLibCheck --outDir .test-build }
Run 'Testes das regras do frontend' { & $node 'tests\duration.test.mjs' }
if (-not $SemTestesDeInterface) { Run 'Testes da interface' { & $node 'node_modules\vitest\vitest.mjs' run } }

# 5. Compilação do frontend (vai para frontend\dist, embutido no executável)
Run 'Compilação do frontend' { & $node 'node_modules\vite\bin\vite.js' build }
Pop-Location

# 6. Executável
& $python -c "import PyInstaller, webview" 2>$null
if ($LASTEXITCODE -ne 0) {
    Run 'Dependências do desktop' { & $python -m pip install -r (Join-Path $root 'backend\requirements-desktop.txt') }
}
Push-Location $root
Run 'Geração do executável' {
    & $python -m PyInstaller --noconfirm --clean --windowed --onefile --name ProjectBoard `
        --workpath 'build\ProjectBoard' --distpath 'dist' `
        --paths backend `
        --add-data 'frontend/dist;frontend/dist' `
        --collect-all webview `
        --collect-all reportlab `
        desktop.py
}
Pop-Location

$exe = Join-Path $root 'dist\ProjectBoard.exe'
if (-not (Test-Path $exe)) { Fail 'O executável não foi gerado.' }
$info = Get-Item $exe
Note ""
Note "Executável: $exe ($([math]::Round($info.Length / 1MB, 1)) MB, $($info.LastWriteTime))"
Note 'RESULTADO: OK'
