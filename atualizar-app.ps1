# Atualiza o João RunIt (antigo Project Board): backup dos dados, testes, compilação do frontend e geração do .exe.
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
$running = Get-Process -Name 'JoaoRunIt', 'ProjectBoard' -ErrorAction SilentlyContinue
if ($running) { Fail 'O João RunIt está aberto. Feche o aplicativo e execute a atualização novamente.' }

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

# 3b. Arquivos que deixaram de existir nesta versão: são movidos (não apagados) para _arquivos-removidos.
$obsolete = @('frontend\src\CalendarPage.tsx','frontend\src\CalendarDayDialog.tsx','frontend\src\calendar-dialog.css','frontend\src\DashboardWidget.tsx','frontend\src\LabelsPage.tsx','frontend\src\RunrunBadge.tsx','frontend\src\RunrunTaskLink.tsx','frontend\src\SpatialAmbience.tsx','frontend\src\JiraStatusMapping.tsx')
$found = $obsolete | Where-Object { Test-Path (Join-Path $root $_) }
if ($found) {
    $moved = Join-Path $root ("_arquivos-removidos\" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    New-Item -ItemType Directory -Path $moved -Force | Out-Null
    foreach ($item in $found) { Move-Item -Path (Join-Path $root $item) -Destination $moved; Note "Movido para _arquivos-removidos: $item" }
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

# 6. Aplicativo
& $python -c "import PyInstaller, webview" 2>$null
if ($LASTEXITCODE -ne 0) {
    Run 'Dependências do desktop' { & $python -m pip install -r (Join-Path $root 'backend\requirements-desktop.txt') }
}
# Ícone do aplicativo (assets\joao-runit.ico), quando existir.
$icon = Join-Path $root 'assets\joao-runit.ico'
$iconArgs = @()
if (Test-Path $icon) { $iconArgs = @('--icon', $icon); Note "Ícone: $icon" } else { Note 'Ícone: assets\joao-runit.ico não encontrado (será usado o ícone padrão).' }
# Executáveis de arquivo único das versões anteriores são movidos para _arquivos-removidos.
foreach ($old in @('dist\ProjectBoard.exe', 'dist\JoaoRunIt.exe')) {
    $oldExe = Join-Path $root $old
    if (Test-Path $oldExe -PathType Leaf) {
        $moved = Join-Path $root ("_arquivos-removidos\" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        New-Item -ItemType Directory -Path $moved -Force | Out-Null
        Move-Item -Path $oldExe -Destination $moved -Force
        Note "Movido para _arquivos-removidos: $old"
    }
}
Push-Location $root
# Pasta (onedir): abre mais rápido que o arquivo único e é o que o instalador distribui.
Run 'Geração do executável' {
    & $python -m PyInstaller --noconfirm --clean --windowed --onedir --name JoaoRunIt `
        --workpath 'build\JoaoRunIt' --distpath 'dist' @iconArgs `
        --paths backend `
        --add-data 'frontend/dist;frontend/dist' `
        --collect-all webview `
        --collect-all reportlab `
        desktop.py
}
Pop-Location

$exe = Join-Path $root 'dist\JoaoRunIt\JoaoRunIt.exe'
if (-not (Test-Path $exe)) { Fail 'O executável não foi gerado.' }
Note ""
Note "Aplicativo: $exe"

# 7. Instalador (Inno Setup 6)
$version = (Select-String -Path (Join-Path $root 'updater.py') -Pattern "APP_VERSION = '([^']+)'").Matches[0].Groups[1].Value
function Find-Iscc {
    @((Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'), (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'), (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe')) |
        Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
$iscc = Find-Iscc
if (-not $iscc -and (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
    Note ""; Note "== Instalação do Inno Setup (necessário uma única vez para gerar o instalador)"
    & winget.exe install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements 2>&1 | ForEach-Object { Add-Content -Path $log -Value "$_" -Encoding UTF8; "$_" } | Out-Host
    $iscc = Find-Iscc
}
if (-not $iscc) {
    Note ""; Note 'AVISO: Inno Setup não encontrado; o instalador não foi gerado. Instale com: winget install JRSoftware.InnoSetup'
} else {
    Run 'Geração do instalador' { & $iscc "/DAppVersion=$version" (Join-Path $root 'installer\JoaoRunIt.iss') }
    $setup = Join-Path $root 'dist\instalador\JoaoRunIt-Setup.exe'
    $info = Get-Item $setup
    Note ""
    Note "Instalador: $setup ($([math]::Round($info.Length / 1MB, 1)) MB, versão $version, $($info.LastWriteTime))"
    # Se o João RunIt já está instalado neste computador, atualiza a instalação (os dados não são tocados).
    $installed = Join-Path $env:LOCALAPPDATA 'Programs\João RunIt\unins000.exe'
    if (Test-Path $installed) {
        Note 'Atualizando a instalação deste computador...'
        # WaitForExit espera só o instalador; -Wait esperaria também o app que ele reabre ao terminar.
        $process = Start-Process -FilePath $setup -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -PassThru
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) { Fail "Atualização da instalação (código $($process.ExitCode))" }
        Note 'Instalação deste computador atualizada.'
    }
}
Note 'RESULTADO: OK'
