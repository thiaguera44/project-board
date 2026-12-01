# Instalador do João RunIt

## Gerar

Rode `atualizar-app.cmd`. Além dos testes e do aplicativo, ele gera:

- `dist\JoaoRunIt\` — o aplicativo em pasta (o que vai dentro do instalador);
- `dist\instalador\JoaoRunIt-Setup.exe` — o instalador para enviar às pessoas.

Na primeira vez, o script instala o Inno Setup 6 com o `winget` (o Windows pode pedir confirmação).
Se o João RunIt já estiver instalado neste computador, o script também atualiza essa instalação.

## O que o instalador faz

- Instala só para o usuário atual, sem senha de administrador, em `%LOCALAPPDATA%\Programs\João RunIt`.
- Cria atalho no Menu Iniciar e, se a pessoa marcar, na Área de Trabalho.
- Verifica se o Microsoft Edge WebView2 existe (vem no Windows 11 e na maioria dos Windows 10 atualizados) e, se faltar, oferece a página de download.
- Aparece em Configurações > Aplicativos instalados, com desinstalação. Ao desinstalar, pergunta se deve apagar os dados (o padrão é manter).

Os dados de cada pessoa ficam em `%LOCALAPPDATA%\Project Board` e nunca vão no instalador.
Cada pessoa conecta o próprio Jira (e-mail e token) na área Jira; o token fica criptografado para aquele usuário do Windows.

## Primeira execução em outro computador

Como o instalador não tem assinatura digital, o Windows mostra "O Windows protegeu o computador".
A pessoa clica em **Mais informações** e depois em **Executar assim mesmo**. Isso acontece só na instalação.

## Publicar uma versão (atualização automática)

1. Aumente a versão em `updater.py` (`APP_VERSION`) e rode `atualizar-app.cmd`.
2. No GitHub, crie uma release com a tag `v<versão>` (ex.: `v1.8.0`).
3. Anexe `dist\instalador\JoaoRunIt-Setup.exe` **com esse nome exato**.

As cópias instaladas procuram `JoaoRunIt-Setup.exe` na release mais recente, baixam, conferem a integridade
e reinstalam em silêncio, reabrindo o app. Para isso o repositório (ou um repositório só de releases) precisa ser público.
