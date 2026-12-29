# Changelog

Todas as alterações relevantes deste projeto serão documentadas aqui.

## [1.16.1] — 2026-12-29 · Status Jira na Lista e aviso ao excluir horas

### Alterado

- **"Status Jira" na Lista de tarefas:** nas tarefas vinculadas, a coluna Status mostra também o status atual no Jira. Ao clicar, aparecem os status que correspondem à coluna da tarefa, como no cartão do Kanban, e a escolha vai para o Jira na hora.
- **Aviso ao excluir horas enviadas:** ao excluir um lançamento que já foi ao Jira, ou cujo envio ainda não foi confirmado, a confirmação avisa que a exclusão vale só no João RunIt e que as horas podem continuar no Jira.
- **Cronômetro fixo aberto por outro programa:** outro programa do mesmo computador pode abrir e fechar a barra "Fixar na tela" pela API local, sem abrir uma segunda barra.

## [1.16.0] — 2026-12-10 · cronômetro fixo na tela

### Alterado

- **Cronômetro fixo na tela:** "Fixar na tela" (antes "Janela flutuante") abre uma barra compacta, sem moldura, que fica por cima das outras janelas, com a tarefa, o projeto, o tempo e o botão de pausar/retomar.
- A seta da barra abre a lista de cronômetros com **Pausar/Retomar**, **Parar e registrar** e **Descartar**; com mais de um, clicar no nome escolhe qual aparece na barra.
- O botão de expandir traz a janela principal do João RunIt para a frente.
- A barra segue a **paleta do sistema**: cor do tema, modo claro/escuro e estilo visual escolhidos em Personalizar, e muda na hora quando você troca o tema.
- A barra pode ser arrastada para qualquer lugar e volta para a mesma posição da próxima vez (se o monitor não estiver mais conectado, volta para o canto inferior direito).

## [1.15.0] — 2026-12-02 · Status Jira no cartão

### Alterado

- **"Status Jira" no cartão da tarefa e no cartão do projeto (épico):** mostra o status atual no Jira e, ao clicar, oferece só os status que correspondem à coluna do cartão e que o workflow permite. A escolha vai para o Jira na hora. O mesmo campo aparece no formulário da tarefa e do projeto e é enviado ao salvar.
- **A aba Status do Jira ficou enxuta:** saiu o mapeamento coluna a coluna por projeto. Ficaram o interruptor "Enviar ao Jira ao mover o cartão ou mudar o status do projeto" (ligado por padrão) e "Sincronizar status agora".
- **Ao mover um cartão:** se o status no Jira já corresponde à coluna, nada é enviado; senão vai o status escolhido da última vez para aquela coluna ou, se houver só um compatível, esse. Com mais de uma opção, o cartão mostra "Escolher status Jira".
- A escolha feita no cartão é lembrada por projeto Jira e por coluna. As escolhas salvas na tela de mapeamento continuam valendo.
- Status do Jira com nome de espera ("Aguardando…", "Paralisado", "Bloqueado"…) caem em Em aguardo automaticamente.

### Corrigido

- Salvar outras preferências do Jira não apaga mais as escolhas de status.
- Um status enviado daqui não volta como mudança do Jira na sincronização seguinte, mesmo quando o mesmo status serve a duas colunas.

## [1.14.0] — 2026-12-02 · novidades de cada versão

### Adicionado

- **Aviso de nova versão com resumo:** quando sair uma versão nova, o app mostra ao abrir o que melhorou, com **Baixar e instalar** ou **Depois**. "Depois" não volta a perguntar por aquela versão; ela continua em Personalizar › Atualizações.
- **"Novidades da versão"** na primeira vez que o app abre depois de atualizar, com o resumo de tudo o que mudou desde a versão que você usava.
- Em Personalizar › Atualizações, a versão disponível mostra "O que há de novo".

### Corrigido

- As preferências da tela (filtros, densidade, página aberta) não eram salvas enquanto a página inicial "Hoje" estava aberta.

## [1.13.0] — 2026-12-02 · status nos dois sentidos

### Adicionado

- **Status de projetos ↔ épicos:** o status do épico no Jira (ex.: "Paralisado", "Aguardando Requisitos", "Em Implantação") passa para o projeto local pelo mapeamento, e mudar o status do projeto aqui transiciona o épico no Jira (opção "Enviar ao Jira ao mudar o status do projeto").
- **Mapeamento completo na aba Status:** cada status do Jira pode ir para uma coluna local (vários para a mesma, como Aguardando e Paralisado → Em aguardo), para tarefas e para projetos, e cada coluna local tem o status de destino no Jira. "Preencher sugestão" completa o que está vazio.
- **Sincronização automática a cada 15 minutos** enquanto o app está aberto, além de ao abrir.
- Tarefas **vinculadas à mão** agora também acompanham o status do Jira (só o status; título e demais campos continuam locais).
- **Conflitos de status de projeto** aparecem em "No Jira → Aqui" com "Usar o do Jira" e "Manter o daqui" (que reenvia ao épico quando o envio está ligado).

### Alterado

- Quando o épico muda no Jira e o projeto também mudou aqui, deixa de valer o Jira automaticamente: vira um conflito para você decidir.
- Um status enviado ao Jira passa a ser a referência da próxima sincronização, evitando conflitos falsos.
- "Sincronizar status agora" também envia o status dos projetos ligados a épicos com mapeamento completo.

## [1.12.1] — 2026-12-02 · importação do Jira sem marcação automática

### Alterado

- A prévia da importação do Jira agora começa **sem nada marcado**: você escolhe o que trazer. Enquanto nada estiver marcado, a barra avisa e "Importar seleção" fica desabilitado.
- **"Marcar" respeita o filtro:** com uma busca, épico ou tipo aplicado, o botão vira "Marcar as filtradas (N)" e marca só as tarefas que aparecem na tela. Sem filtro, "Marcar todas (N)". A contagem avisa quando há tarefas marcadas fora do filtro atual.
- **Lista de épicos:** "Buscar épico" filtra a lista enquanto você digita, e "Marcar os filtrados (N)" marca só os épicos que estão aparecendo.

## [1.12.0] — 2026-12-02 · exclusão de projetos em massa

### Adicionado

- **Selecionar projetos** na tela Projetos: marque vários (ou "Selecionar todos" os que estão na tela) e use **Excluir selecionados** para mover os projetos e as tarefas deles para a lixeira de uma vez. A confirmação mostra quantos projetos e tarefas serão movidos.
- A exclusão em massa é tudo ou nada: se algum projeto tiver cronômetro ligado, nada é excluído e a mensagem diz qual é. Cada projeto pode ser restaurado depois pela Lixeira, como na exclusão individual.
- Só entram os projetos visíveis: um projeto escondido pela busca ou pelo filtro de status nunca é excluído junto.

## [1.11.0] — 2026-12-02 · nova tela do Jira

### Alterado

- **Resumo do Jira** redesenhado: conexão com indicador "Conectado", site e "sincronizado há X min", interruptor "Sincronizar ao abrir" e quatro indicadores com ícone (tarefas vinculadas, horas a enviar com atalho "Revisar e enviar", atualizadas e conflitos). Conflitos mostram "No Jira → Aqui" lado a lado.
- **Configurações em abas** no lugar das cinco seções recolhidas: Importar tarefas, Horas, Status, Conta e Histórico. A aba Horas mostra um contador quando há falhas ou registros pendentes. As abas funcionam com as setas do teclado, Home e End.
- **Importação guiada** em três etapas (Projeto e filtros, Prévia, Importar), mantendo os filtros por responsável, épicos e tipo da 1.10. Cada item mostra a chave do Jira e a etiqueta Nova / Atualização / Bloqueada, e uma barra fixa mostra o total selecionado com o botão "Importar seleção".
- **Horas e Envios e status**: contadores por situação (Todas, Pendente, Falhou, Conferir no Jira, Enviado) que também filtram a lista; cada linha mostra chave, tarefa, tempo e situação com ícone e cor, com as ações à direita.
- **Mapeamento de status** visual: cada coluna do quadro com sua cor e uma seta para o status de destino no Jira.
- **Conta**: e-mail e site conectados; "Alterar conexão" abre o formulário no lugar e "Desconectar" aparece como ação de risco.
- **Primeira conexão** com passo a passo (criar token, preencher, testar) e link direto para a página de tokens da Atlassian.

### Corrigido

- O resumo do Jira aparece logo após conectar ou desconectar, sem trocar de página.
- Se o histórico de sincronizações não puder ser lido, a central mostra só o erro e "Tentar novamente", em vez de contadores zerados e "Jira não configurado".

### Compatibilidade

- Sem mudanças de dados, backend ou fluxo: as mesmas ações, confirmações e mensagens. Funciona nos visuais Tech e Clássico, claro e escuro.

## [1.10.0] — 2026-12-02 · filtros do Jira

### Adicionado

- **Filtro por responsável** na importação do Jira: qualquer pessoa, você, sem responsável ou alguém buscado pelo nome no projeto.
- **Lista de épicos:** em vez de carregar o projeto inteiro, "Listar épicos" mostra só os épicos (do responsável escolhido), com status, responsável e aviso de "já importado". Você marca os que quer e a prévia traz apenas esses épicos e suas tarefas.
- **Tarefas filtradas** por responsável, tipo de item e período de atualização (7, 30 ou 90 dias).
- **Responsável do projeto** na escolha do projeto Jira: a lista mostra quem lidera cada projeto e pode ser filtrada por esse nome.

### Alterado

- Os filtros agora são aplicados pelo próprio Jira na consulta, então quadros e épicos que não interessam nem chegam a ser baixados.
- A importação começa por padrão em "Épicos escolhidos", com você como responsável e "Criar um projeto local para cada épico" marcado.
- O campo "Épico específico" foi substituído pela busca na lista de épicos (a chave continua funcionando na busca).

## [1.9.1] — 2026-12-02 · nome do aplicativo fixo

### Alterado

- O nome do aplicativo agora é sempre **João RunIt**: o campo "Nome do quadro" saiu de Personalizar, e quadros que tinham outro nome passam a mostrar João RunIt. O nome do perfil continua editável em "Editar perfil".
- Backups antigos com outro nome de quadro continuam sendo restaurados normalmente; só o nome é ignorado.

## [1.9.0] — 2026-12-01 · visual Tech

### Adicionado

- **Visual "Tech"**, agora o padrão: fundo com grade de pontos e luz ambiente discreta, linhas finas de luz no topo dos painéis, numerais monoespaçados para tempo, contagens e datas, e brilho apenas onde algo está vivo (cronômetro rodando, item ativo, foco).
- Cronômetro em destaque: a barra do topo mostra um indicador pulsante e o tempo em evidência; o cartão com cronômetro rodando ganha contorno aceso e o selo "AO VIVO".
- Kanban com faixa de cor por status no topo de cada coluna, contadores em pílula e etiquetas de prioridade/status em contorno fino, com as mesmas cores em todo o app.
- Opção **Personalizar › Visualização e organização › Visual** para voltar ao visual **Clássico** a qualquer momento (salva nas preferências).

### Alterado

- Nos cartões do Kanban, os botões ↑ ↓ aparecem ao passar o mouse ou focar o cartão (continuam acessíveis pelo teclado e sempre visíveis em telas de toque), e as ações de tempo ficam lado a lado.
- As cinco paletas (Azul, Verde, Roxo, Terracota, Grafite) ganharam versões mais vivas no visual Tech, nos modos claro e escuro, mantendo contraste mínimo de 4,5:1 nos textos.

### Compatibilidade

- Nenhuma mudança de dados ou de fluxo. O visual Clássico é exatamente o da versão 1.8.0.
- Movimento reduzido do Windows desliga o pulso e as transições; o modo de alto contraste remove os efeitos decorativos.

## [1.8.0] — 2026-12-01 · instalador

### Adicionado

- **Instalador (`JoaoRunIt-Setup.exe`)** para enviar a colegas: instala por usuário, sem senha de administrador, cria atalhos, verifica o WebView2 e aparece em Aplicativos instalados com desinstalação (que pergunta se os dados devem ser apagados; o padrão é manter). Detalhes em `docs/instalador.md`.
- O `atualizar-app.cmd` gera o instalador (instalando o Inno Setup na primeira vez) e atualiza a instalação deste computador, se houver.

### Alterado

- O aplicativo passa a ser gerado em pasta (`dist\JoaoRunIt\`), que abre mais rápido e costuma gerar menos alertas de antivírus.
- Cópias instaladas se atualizam pelo instalador publicado no GitHub (`JoaoRunIt-Setup.exe`), em silêncio, e reabrem o app ao terminar.

## [1.7.0] — 2026-12-01 · João RunIt

### Alterado

- **Novo nome: João RunIt.** Janela, notificações, janela dos cronômetros e backups exportados passam a usar o novo nome. O executável agora é `JoaoRunIt.exe`.
- Quadros que ainda tinham o nome padrão antigo ("project-board" ou "Project Board") passam a se chamar "João RunIt". Um nome escolhido por você é mantido.
- Ícone próprio no executável, na barra de tarefas e no menu lateral.

### Compatibilidade

- Os dados continuam na mesma pasta (`%LOCALAPPDATA%\Project Board`): nada é movido nem migrado de lugar.
- A atualização automática aceita tanto `JoaoRunIt.exe` quanto `ProjectBoard.exe` nas versões publicadas no GitHub.
- Na atualização, o `dist\ProjectBoard.exe` antigo é movido para `_arquivos-removidos`. Atalhos fixados no executável antigo precisam ser refeitos uma vez.

## [1.6.0] — 2026-12-01 · acabamento visual (etapa 3 de 3)

### Adicionado

- **Busca rápida (Ctrl+K):** abre uma caixa única para ir a qualquer tela, criar tarefa, projeto ou lançamento de horas e abrir qualquer tarefa ou projeto pelo nome ou pela chave do Jira. Funciona sem acentos e só com o teclado (setas e Enter). Também abre pelo atalho "Ctrl K" na caixa de busca do topo.

### Alterado

- Visual mais calmo: sem o brilho que seguia o mouse, sem efeito de vidro, superfícies com uma borda só e sem sombras empilhadas; os cartões não "pulam" ao passar o mouse.
- Uma escala de texto única (títulos menores e mais firmes) e controles um pouco mais compactos.
- Cores com significado: os ícones dos resumos ficam neutros; a cor de destaque aparece só onde há algo a fazer (horas pendentes de envio ao Jira) e o vermelho só quando há atraso.
- Cartões do Kanban mostram a prioridade crítica ou alta como uma faixa fina na borda.
- A tela Hoje só mostra "Prazos próximos" quando existe algum prazo.
- Verde, âmbar e vermelho passaram a ser cores do tema, corretas também no modo escuro.
- Personalizar ficou só com densidade, tipo de cartão e informações exibidas (sem os painéis do antigo Dashboard).

### Removido

- Código que não era mais usado: tela de Calendário, Dashboard antigo, página de Etiquetas, componentes do Runrun.it e o efeito de luz do fundo (que também consumia processamento a cada movimento do mouse).

## [1.5.0] — 2026-12-01 · Jira no dia a dia (etapa 2 de 3)

### Adicionado

- **Sincronizar ao abrir:** ao iniciar, o aplicativo atualiza em segundo plano as tarefas já importadas do Jira. Não cria tarefas nem projetos e preserva o que foi alterado só aqui. Pode ser desligado na área Jira.
- **Resumo do Jira:** conexão, última sincronização, tarefas vinculadas, horas pendentes e o botão "Sincronizar agora".
- **Conflitos explicados:** quando o mesmo campo mudou aqui e no Jira, a área Jira mostra "No Jira" × "Aqui" com os botões "Usar o do Jira" e "Manter o daqui". A tela Hoje avisa quando há conflitos.
- **Projetos de épico seguem o épico:** quando o status do épico muda no Jira, o projeto acompanha (planejado, em andamento ou concluído). Uma escolha local vale até o épico mudar de novo.
- **Vincular rápido:** em projetos que já trabalham com o Jira, os cartões sem vínculo oferecem "Vincular ao Jira" com busca direta. Quadros pessoais não mostram o botão.
- **Fim do dia:** a antiga Revisão diária ganhou três passos (conferir lançamentos, tarefas sem horas, enviar), o botão "Enviar todos os disponíveis", a conferência de envios incertos e o vínculo de registros sem Jira na própria linha.

## [1.4.0] — 2026-12-01 · navegação simplificada (etapa 1 de 3)

### Alterado

- O menu passa de 14 telas para 5 áreas: **Hoje**, **Tarefas**, **Horas**, **Projetos** e **Jira**. Arquivados, Lixeira e Personalizar ficam no bloco Configurações.
- **Hoje** substitui o Dashboard: horas do dia, tarefas em andamento, horas pendentes de envio ao Jira (com atalho para revisar e enviar) e prazos dos próximos 7 dias.
- **Tarefas** abre no Quadro Kanban, com a Lista ao lado e filtros rápidos: Minhas, Atrasadas, Vencem em 7 dias e Horas pendentes no Jira.
- **Projetos** reúne os relatórios; **Jira** reúne conexão, importação, envios e status.
- O formulário de tarefa ficou com os campos essenciais. Etiquetas, dependências, recorrência, checklist, anexos e anotações saíram da interface, mas os dados existentes são preservados ao editar.
- O Calendário deu lugar ao filtro "Vencem em 7 dias"; o histórico de movimentações fica dentro de cada tarefa.
- Projetos e tarefas pessoais (sem Jira) continuam com criação completa.

## [1.3.0] — 2026-12-01 · melhorias de uso e confiabilidade

### Novidades

- Projetos com status (planejado, em andamento, em aguardo, concluído), prioridade, início e prazo. A tela de projetos mostra progresso, horas realizadas × estimadas, atraso e filtro por status. Na atualização, projetos com todas as tarefas concluídas passam a "Concluído".
- Estimado × realizado no cartão do Kanban (verde, âmbar a partir de 80%, vermelho ao exceder) e destaque na tabela de tarefas.
- Limite opcional de tarefas na coluna Fazendo: o quadro destaca o excesso e pede confirmação antes de mover.
- Aviso de cronômetro esquecido: após o número de horas configurado (padrão 3 h), o quadro destaca o cronômetro e o Windows notifica uma vez por sessão.
- Atalhos de teclado: N (nova tarefa), / (busca), T (cronômetro da tarefa em foco) e ? (lista de atalhos).

### Revisão de confiabilidade e desempenho

#### Corrigido

- Horas registradas depois das 21h (horário de Brasília) apareciam no dia seguinte nos relatórios e na revisão diária. Agora cada registro guarda o dia local de trabalho (`work_date`); os registros existentes são convertidos na atualização.
- Uma tarefa concluída com o cronômetro em andamento continuava contando tempo. Agora o cronômetro é parado e as horas são registradas, inclusive na importação do Jira.
- O filtro de regras do frontend ainda esperava o filtro do Runrun.it (teste desatualizado).

#### Adicionado

- Data de conclusão das tarefas (`completed_at`), preenchida para as tarefas já concluídas a partir do histórico.
- Início e fim reais das sessões do cronômetro nos registros de horas; o envio ao Jira usa o início real.
- Ordem manual dos cartões salva no banco (antes ficava só no navegador). A ordem antiga é migrada automaticamente.
- Envio de anexos como arquivo binário, sem conversão para base64.

#### Desempenho

- SQLite em modo WAL com espera de bloqueio, para que backup, fila de sincronização e telas não disputem o banco.
- Índices para horas por tarefa e por dia.
- `/api/board` agrupa etiquetas e dependências uma única vez e a resposta é compactada (gzip).
- Após cada alteração só o quadro é recarregado (antes eram três consultas).
- Mover cartões no Kanban é imediato (atualização otimista, revertida em caso de erro).
- Somatórios e buscas por tarefa usam tabelas de consulta montadas uma vez por carga.
- A verificação dos cronômetros pausa com a janela minimizada, também na janela flutuante.
- Páginas pouco usadas (Jira, Relatórios, Calendário, Sincronizações, Revisão diária e Lixeira) carregam sob demanda.

#### Removido

- Restos do Runrun.it: colunas, tabelas no modelo e componentes vazios. Os valores ainda existentes são arquivados na tabela `legacy_runrun_archive` antes da remoção das colunas.
- Gravação duplicada das movimentações: a tela Histórico passa a ler o histórico completo das tarefas, mantendo as movimentações antigas.

## [1.2.0] — preparada em 2026-10-07, aguardando validação

### Adicionado

- Navegação agrupada e favoritos, cartões e Dashboard personalizáveis.
- Densidade compacta/confortável, filtros em janela, confirmações discretas e cabeçalho de sincronizações.
- Revisão visual e adaptação para janelas menores nos modos claro e escuro.

- Integração Jira Cloud com vínculos, importação revisável, conflitos, horas, status e histórico.
- Conferência de horas Jira com referência única e revisão de registros antigos.
- Central de sincronizações Jira e Runrun.it, com filtros de pendências e falhas.
- Fila de operações em segundo plano, progresso e resultados individuais, sem repetição automática após interrupção.
- Revisão diária de horas com escolha da data e envio seletivo por integração.
- Edição lateral de tarefas com janelas de detalhes.
- Kanban e tabela com listas progressivas: Mais tarefas e Mostrar menos.
- Lixeira recuperável, backup automático, histórico detalhado, filtros salvos e calendário interativo.
- Testes automatizados da interface, além dos cenários de backend e regras frontend.

### Alterado

- Estrutura do backend e das telas dividida em módulos menores.
- Envio de horas na fila preserva a seleção e confere alterações no destino antes de começar.

Publicação ainda pendente de teste dos novos fluxos nas contas reais.

## Alterações anteriores


### Adicionado

- Atualizador integrado que consulta Releases do GitHub, avisa sobre versões novas, valida o executável baixado e reinicia o aplicativo após a substituição.

### Alterado

- Interface dividida em módulos de navegação, cabeçalho, configurações, duração e acesso à API; modelos e validações do backend separados das rotas.
- Anexos em tarefas, com arquivos de até 20 MB, abertura pelo aplicativo padrão, remoção individual e preservação no arquivamento e backup.
- Notificações nativas do Windows para prazos próximos, tarefas atrasadas e tarefas desbloqueadas, com controle nas configurações e prevenção de alertas repetidos.
- Calendário mensal e semanal de prazos, com navegação por períodos, criação de tarefa em uma data, acesso à edição e relação de tarefas sem prazo.
- Tarefas recorrentes diárias, semanais ou mensais, com término opcional, próxima ocorrência automática e checklist reiniciado.
- Etiquetas personalizadas com cores, associação a tarefas, filtro rápido e preservação no backup.
- Anotações com autor e data dentro das tarefas, preservadas no arquivamento e no backup.
- Dependências entre tarefas, com bloqueios visíveis, validação de conclusão e proteção contra ciclos.
- Backup completo em JSON e restauração validada de projetos, tarefas, horas, histórico, cronômetros, perfil e personalização.
- Arquivamento e restauração de projetos e tarefas, preservando horas e histórico em uma área dedicada.
- Checklists nas tarefas, com criação, conclusão, reabertura, exclusão e progresso visível no Kanban.
- Avisos de prazo no cabeçalho e no Dashboard para tarefas atrasadas, com vencimento hoje ou nos próximos três dias.
- Personalização do nome do quadro e da paleta de cores, persistida entre as aberturas do aplicativo.
- Modos claro e escuro persistentes, aplicados também à janela flutuante dos cronômetros.
- Edição e exclusão de registros de horas pela tela de horas registradas.
- Relatórios com filtros de período e projeto, comparação entre estimado e realizado, atrasos, produtividade diária e exportação em CSV e PDF.
- Suíte automatizada executável por `test-project.ps1`, cobrindo os principais fluxos do backend e as conversões de duração do frontend.
- Botões no Kanban para registrar horas manualmente ou iniciar o cronômetro da tarefa.
- Cronômetros simultâneos em tarefas diferentes, persistentes entre reinicializações, com controles individuais para registrar ou descartar.
- Pausa e retomada por cronômetro no Kanban e na janela flutuante, preservando o tempo acumulado ao fechar o aplicativo.
- Janela flutuante no aplicativo desktop para acompanhar os cronômetros enquanto o quadro está minimizado.
- Perfil local com nome de exibição editável e pedido de nome no primeiro uso.
- Nome do perfil como responsável padrão de novas tarefas, sem alterar tarefas existentes.
- Aplicativo de desktop para Windows, distribuído em um único `ProjectBoard.exe`.
- Script `build-desktop.ps1` para compilar o frontend e gerar o executável.
- Banco do aplicativo de desktop em `%LOCALAPPDATA%\Project Board`, preservado entre atualizações.
- API FastAPI para projetos, tarefas, registro de horas e consulta do painel.
- Persistência em SQLite com SQLAlchemy e criação automática das tabelas.
- Interface React com TypeScript e Vite, inspirada na referência visual.
- Cadastro, edição e exclusão de projetos e tarefas.
- Kanban com movimentação por arrastar e soltar e histórico de mudanças de status.
- Dashboard com indicadores, gráficos e tabela de tarefas.
- Busca e filtros por projeto, prioridade e status.
- Registro de tempo trabalhado com observação e estimativa por tarefa.
- Estilos adaptáveis à largura da tela.

### Alterado

- Configurações da interface, cartões do Kanban, tela de etiquetas e regras de recorrência e dependências separados em módulos próprios.
- Tipos, cálculos de exportação e tela de relatórios separados em módulos próprios para facilitar manutenção.
- Mensagem de falha de conexão apresentada em português, com orientação para tentar novamente.
- Indicadores reorganizados em duas colunas em telas estreitas e nome completo do quadro exibido sem reticências.
- Preenchimento de durações em campos separados de horas e minutos.
- Apresentação dos tempos nas listas, tabelas e indicadores como `30min` ou `1h 15min`, preservando o armazenamento decimal existente.
- Validação de minutos entre 0 e 59 e de registros entre 1 minuto e 24 horas na interface.
- README atualizado com instalação, execução, API, regras e limitações atuais.
- Diário de aprendizado com etapas, evidências dos testes e verificações pendentes.

### Validação

- Layout validado em quatro larguras, sem transbordamento horizontal, e recuperação de conexão validada após interrupção da API.
- Suíte completa validada com 30 testes do backend e 5 grupos de testes do frontend.
- Edição de registros validada com preservação da data original; exclusão validada pela suíte automatizada.
- Exclusões e proteções validadas por testes automatizados, incluindo preservação dos registros de horas e do histórico.
- Executável avulso iniciado a partir de outra pasta, com interface e API local respondendo.
- Compilação do frontend e verificação do TypeScript concluídas com sucesso.
- Verificações pontuais de conversão e limites de duração concluídas com sucesso.
- Fluxos principais testados manualmente pelo autor; detalhes e limites no diário de aprendizado.

## [0.0.1] - 2026-06-18

### Added

- Estrutura inicial do projeto
- README
- Git
- .gitignore
