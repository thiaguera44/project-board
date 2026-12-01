# Project Board

Sistema de gerenciamento de projetos desenvolvido por Thiago Rocha para uso pessoal e estudo de desenvolvimento de software.

## Objetivo

Organizar projetos de trabalho com um painel Kanban, controle de horas, acompanhamento de prazos e indicadores de produtividade. O projeto também funciona como laboratório de aprendizado de desenvolvimento de software.

## Estado atual

Primeira versão funcional para execução local, com frontend conectado à API e persistência em SQLite. Os principais fluxos foram testados manualmente durante o desenvolvimento. Consulte o [diário de aprendizado](docs/learning_journal.md) para os resultados e as pendências de validação.

## Tecnologias

- **Backend:** Python, FastAPI, SQLAlchemy e SQLite.
- **Frontend:** React, TypeScript, Vite e Lucide React (ícones).

## Funcionalidades disponíveis

- Cadastro, edição e exclusão de projetos e tarefas.
- Tarefas com projeto, responsável, prioridade, prazo e tempo estimado.
- Perfil com nome de exibição configurável; o nome aparece no espaço de trabalho e preenche o responsável de novas tarefas.
- Nome completo do quadro personalizável, cinco paletas de cores e modos claro ou escuro salvos localmente.
- Backup completo em JSON e restauração com validação antes de substituir os dados atuais.
- Arquivamento de projetos e tarefas com área dedicada para restauração.
- Checklists dentro das tarefas, com acompanhamento do progresso nos cartões do Kanban.
- Avisos para tarefas atrasadas, com vencimento no dia ou nos próximos três dias, com acesso direto pelo cabeçalho.
- Notificações do Windows para prazos próximos, atrasos e tarefas desbloqueadas enquanto o aplicativo estiver aberto ou minimizado; podem ser desativadas nas configurações.
- Tarefas recorrentes diárias, semanais ou mensais, com data final opcional e criação da próxima ocorrência ao concluir a atual.
- Etiquetas personalizadas com nome, cor, associação a várias tarefas, busca e filtro rápido.
- Anotações nas tarefas com autor, data e hora, preservadas durante o arquivamento.
- Anexos de documentos e imagens nas tarefas, com abertura no programa padrão, remoção individual e limite de 20 MB por arquivo.
- Dependências entre tarefas, com destaque de bloqueios e proteção contra conclusão antecipada ou ciclos.
- Calendário mensal e semanal para visualizar prazos, criar tarefas em uma data e localizar tarefas ainda sem prazo.
- Kanban com os status A fazer, Fazendo, Em aguardo e Concluído.
- Movimentação por arrastar e soltar ou edição do status no formulário.
- Registro manual de tempo trabalhado com observação.
- Registro manual de horas diretamente no cartão da tarefa no Kanban.
- Cronômetros simultâneos em tarefas diferentes, com pausa, retomada, parada para registrar o tempo e opção de descartar cada um. O tempo pausado não entra no registro.
- Janela flutuante dos cronômetros que permanece visível quando o quadro é minimizado no aplicativo desktop.
- Preenchimento de estimativas e registros em campos separados de horas e minutos.
- Exibição de durações como `30min`, `1h` e `1h 15min`.
- Dashboard com indicadores, distribuição das tarefas por prioridade, horas por projeto e percentual concluído.
- Busca de tarefas por título, responsável ou nome do projeto; busca de projetos por nome.
- Filtros de tarefas por projeto, prioridade e status.
- Histórico de mudanças de status.
- Relatórios por período e projeto com tempo estimado versus realizado, atrasos e produtividade diária.
- Exportação dos lançamentos filtrados em CSV compatível com Excel e do relatório completo em PDF.
- Verificação automática de novas versões nas Releases do GitHub, com download, validação, instalação e reinício pelo próprio aplicativo.
- Layout adaptável à largura da tela.

## Como executar no Windows (PowerShell)

### Aplicativo de desktop

O aplicativo empacotado fica em `dist/ProjectBoard.exe`. Ele pode ser copiado sozinho para a Área de Trabalho ou outra pasta. Não é necessário iniciar Python, Node.js ou dois servidores manualmente. Os dados ficam em `%LOCALAPPDATA%\Project Board\project_board.db` e permanecem disponíveis após recompilar ou mover o executável.

Para gerar ou atualizar o executável a partir do código, instale Python, Node.js e npm; crie o ambiente virtual conforme a seção abaixo; e execute na raiz do projeto:

```powershell
.\build-desktop.ps1
```

O script instala as dependências, compila o React e gera `dist/ProjectBoard.exe`. Esta versão foi preparada para Windows. Para levar os dados de uma execução anterior do projeto, feche o aplicativo e copie `backend/project_board.db` para `%LOCALAPPDATA%\Project Board\project_board.db` antes de abri-lo novamente.

Na primeira abertura, informe seu nome de exibição. Depois, clique no cartão do perfil na barra lateral ou no avatar do topo para alterá-lo. O nome fica salvo no banco local; mudar o perfil não altera o responsável das tarefas existentes. O perfil identifica quem usa esta instalação, sem criar contas ou separar os dados por pessoa.

### Atualizar o executável

Feche o Project Board e clique duas vezes em `atualizar-app.cmd`, na raiz do projeto. O script:

1. copia os dados atuais para `%LOCALAPPDATA%\Project Board\backup-antes-da-atualizacao\<data-hora>`;
2. roda os testes do backend, do frontend e da interface (para na primeira falha);
3. compila o frontend e gera `dist\ProjectBoard.exe`.

O registro completo fica em `atualizacao.log`. Ao abrir a nova versão, o banco é atualizado automaticamente.

### Execução para desenvolvimento

#### Pré-requisitos

Tenha Python e Node.js com npm instalados. O ambiente usado na validação foi Python 3.12.0, Node.js 18.20.8 e npm 10.8.2; estas são as versões observadas, não uma recomendação de versões para produção.

Abra o terminal na pasta raiz `project-board`. Os comandos abaixo usam diretamente o Python do ambiente virtual, sem precisar ativá-lo.

#### 1. Preparar o backend

Se a pasta `backend/.venv` ainda não existir, crie o ambiente virtual:

```powershell
python -m venv backend/.venv
```

Instale as dependências:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Inicie a API a partir da raiz do projeto:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Mantenha esse terminal aberto. Endereços:

- [API](http://127.0.0.1:8000/)
- [Documentação interativa](http://127.0.0.1:8000/docs)

### Testes automatizados

Na raiz do projeto, execute:

```powershell
.\test-project.ps1
```

O comando verifica o TypeScript, todos os minutos entre 0 e 24 horas e os fluxos do backend, incluindo projetos, tarefas, recorrências, horas, histórico, perfil, personalização, exclusões e cronômetros. Os testes usam bancos temporários em memória e não alteram os dados do aplicativo.

#### 2. Preparar o frontend

Abra um segundo terminal na raiz do projeto:

```powershell
cd frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

O comando `npm ci` instala as versões registradas no arquivo de dependências; só precisa ser repetido ao preparar o ambiente ou atualizar dependências.

Acesse o [Project Board](http://127.0.0.1:5173/). O Vite encaminha as chamadas `/api` para a API na porta 8000. Ambos os servidores precisam estar em execução.

Para encerrar cada servidor, pressione `Ctrl+C` no respectivo terminal. Para voltar a usar o sistema, execute novamente os comandos de inicialização da API e do frontend; não é necessário reinstalar tudo.

#### 3. Verificar a compilação do frontend

Dentro da pasta `frontend`:

```powershell
npm run build
```

Esse comando verifica o TypeScript e gera os arquivos em `frontend/dist`. A configuração atual de comunicação com a API é para o servidor de desenvolvimento; uma publicação precisa de configuração própria de hospedagem e encaminhamento de `/api`.

## Primeiro uso

1. Abra **Projetos** e cadastre um projeto.
2. Clique em **Abrir quadro** e crie uma tarefa.
3. Movimente a tarefa pelo Kanban.
4. Em **Horas registradas**, selecione a tarefa e registre o tempo trabalhado.
5. Consulte os indicadores do **Dashboard** e o **Histórico**.

Uma instalação com banco novo começa vazia. Os projetos e registros simulados usados durante os testes pertencem ao banco local, não são dados carregados automaticamente.

## Regras e limites atuais

- Minutos aceitos nos formulários: de 0 a 59, com horas e minutos inteiros.
- Cada registro de trabalho na interface deve ter entre 1 minuto e 24 horas.
- Os cronômetros em andamento continuam contando enquanto o aplicativo está fechado; os pausados permanecem congelados. Cada tarefa pode ter um cronômetro, e várias tarefas podem ser cronometradas ao mesmo tempo. Ao parar um deles, seu tempo é arredondado ao minuto mais próximo, com mínimo de 1 minuto, e aparece em **Horas registradas** com a observação `Cronômetro`. O registro guarda o início real da sessão (mesmo após pausas) e o momento em que parou.
- No Kanban, clique em **Janela flutuante** para abrir o painel dos cronômetros acima das demais janelas. Ele permite pausar, retomar, parar ou descartar cada contagem sem restaurar o quadro.
- Ao concluir uma tarefa (inclusive arrastando-a para **Concluído**), um cronômetro em andamento é parado automaticamente e suas horas são registradas; a tarefa passa a ter data de conclusão, que é limpa se ela for reaberta.
- As horas pertencem ao dia local em que o trabalho foi feito (campo `work_date`). Assim, um cronômetro iniciado às 22h30 não aparece no dia seguinte nos relatórios e na revisão diária. Os horários continuam armazenados em UTC.
- Projetos têm status (planejado, em andamento, em aguardo, concluído), prioridade, início e prazo. Um projeto com prazo vencido e não concluído aparece como atrasado.
- O cartão mostra o tempo realizado sobre a estimativa: verde, âmbar a partir de 80% e vermelho quando passa da estimativa.
- Em **Personalizar quadro** é possível definir um limite para a coluna **Fazendo** (0 = sem limite) e após quantas horas um cronômetro ligado é sinalizado como possivelmente esquecido (padrão 3 h; 0 desliga). Vários cronômetros podem continuar rodando ao mesmo tempo.
- Atalhos: **N** nova tarefa, **/** busca, **T** cronômetro da tarefa em foco, **?** lista de atalhos.
- A ordem manual dos cartões no Kanban fica salva no banco e acompanha backups e restaurações.
- Estimativas podem ser zero e têm limite de 100.000 horas.
- A API e o banco ainda armazenam horas decimais; a conversão é feita pelo frontend. Por exemplo, 1h 30min corresponde a `1.5` na API. Valores existentes são exibidos com arredondamento ao minuto mais próximo.
- Os indicadores do dashboard consideram as tarefas filtradas. Projetos ativos são os projetos com pelo menos uma tarefa não concluída no conjunto filtrado.
- Uma tarefa é atrasada quando tem prazo anterior à data atual e não está concluída.
- Uma tarefa recorrente precisa ter prazo. Ao concluí-la, o sistema cria a próxima ocorrência em **A fazer**, preserva seus dados e reinicia os itens do checklist. A data final, quando informada, limita a criação de novas ocorrências.
- Um projeto com tarefas não pode ser excluído: primeiro é necessário transferir ou excluir suas tarefas.
- Excluir uma tarefa preserva os registros de horas e as movimentações anteriores. Esses registros continuam nas respectivas listas; o dashboard soma horas das tarefas ainda presentes no conjunto filtrado.
- A tela **Histórico** mostra as mudanças de status, lidas do histórico completo das tarefas (que também registra os demais campos) e das movimentações antigas.
- A lista de horas apresenta o total geral, sem aplicar os filtros de tarefas.

## Dados e estrutura

Na execução para desenvolvimento, o banco `backend/project_board.db` é criado automaticamente na primeira inicialização da API. No aplicativo de desktop, o banco fica em `%LOCALAPPDATA%\Project Board\project_board.db`. Para fazer uma cópia de segurança simples, encerre a API ou o aplicativo antes de copiar esse arquivo. O banco usa o modo WAL: com o aplicativo aberto existem também os arquivos `project_board.db-wal` e `-shm`, que são incorporados ao banco quando ele é fechado. Prefira o backup pelo próprio aplicativo.

```text
project-board/
├── backend/
│   ├── app/main.py          # Inicialização e rotas da API
│   ├── app/models.py        # Modelos e índices do banco de dados
│   ├── app/schemas.py       # Validação das entradas e dos backups
│   ├── app/task_rules.py    # Regras de recorrência e dependências
│   ├── app/notifications.py # Regras dos alertas do Windows
│   ├── requirements.txt     # Dependências Python
│   └── project_board.db     # Banco local, criado ao iniciar a API
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Estado e composição das telas
│   │   ├── AppSidebar.tsx   # Navegação e filtros laterais
│   │   ├── AppHeader.tsx    # Cabeçalho, busca e avisos
│   │   ├── WorkspaceModals.tsx # Perfil, aparência, backup e atualizações
│   │   ├── DurationFields.tsx # Campos reutilizáveis de duração
│   │   ├── api.ts           # Comunicação centralizada com a API
│   │   ├── CalendarPage.tsx # Visualização mensal dos prazos
│   │   ├── KanbanTaskCard.tsx # Cartão e controles das tarefas no Kanban
│   │   ├── calendar.ts      # Cálculos e navegação do calendário
│   │   ├── LabelsPage.tsx   # Gerenciamento de etiquetas
│   │   ├── boardConfig.ts   # Textos, temas e formatadores compartilhados
│   │   ├── duration.ts      # Conversão e apresentação de durações
│   │   ├── main.tsx         # Entrada do React
│   │   └── styles.css       # Estilos e adaptação de layout
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
├── docs/learning_journal.md
├── assets/
├── README.md
├── CHANGELOG.md
└── .gitignore
```

## API disponível

| Método | Caminho | Finalidade |
|---|---|---|
| GET | `/` | Identificação da API |
| GET | `/api/board` | Consultar projetos, tarefas, horas e histórico |
| GET | `/api/profile` | Consultar o nome de exibição |
| PUT | `/api/profile` | Atualizar o nome de exibição |
| GET | `/api/settings` | Consultar nome, paleta e aparência do quadro |
| PUT | `/api/settings` | Atualizar nome, paleta e aparência do quadro |
| GET | `/api/backup` | Exportar uma cópia completa dos dados |
| POST | `/api/backup/restore` | Validar e restaurar uma cópia completa dos dados |
| POST | `/api/projects/{project_id}/archive` | Arquivar um projeto e ocultar suas tarefas |
| POST | `/api/projects/{project_id}/restore` | Restaurar um projeto arquivado |
| POST | `/api/projects` | Criar projeto |
| PUT | `/api/projects/{project_id}` | Atualizar projeto |
| DELETE | `/api/projects/{project_id}` | Excluir projeto sem tarefas |
| POST | `/api/tasks` | Criar tarefa |
| PUT | `/api/tasks/order` | Salvar a ordem manual dos cartões do Kanban |
| PUT | `/api/tasks/{task_id}` | Atualizar tarefa e registrar mudança de status |
| DELETE | `/api/tasks/{task_id}` | Excluir tarefa |
| POST | `/api/tasks/{task_id}/archive` | Arquivar uma tarefa |
| POST | `/api/tasks/{task_id}/restore` | Restaurar uma tarefa arquivada |
| POST | `/api/tasks/{task_id}/checklist` | Adicionar um item ao checklist da tarefa |
| PUT | `/api/checklist/{item_id}` | Atualizar ou concluir um item do checklist |
| DELETE | `/api/checklist/{item_id}` | Excluir um item do checklist |
| POST | `/api/tasks/{task_id}/comments` | Adicionar uma anotação à tarefa |
| DELETE | `/api/comments/{comment_id}` | Excluir uma anotação |
| POST | `/api/tasks/{task_id}/attachments/upload?name=` | Enviar um anexo como arquivo binário (até 20 MB) |
| POST | `/api/labels` | Criar uma etiqueta personalizada |
| PUT | `/api/labels/{label_id}` | Atualizar nome e cor de uma etiqueta |
| DELETE | `/api/labels/{label_id}` | Excluir uma etiqueta e removê-la das tarefas |
| POST | `/api/entries` | Registrar horas trabalhadas |
| PUT | `/api/entries/{entry_id}` | Editar um registro de horas |
| DELETE | `/api/entries/{entry_id}` | Excluir um registro de horas |
| POST | `/api/timer/start` | Iniciar o cronômetro de uma tarefa |
| POST | `/api/timer/{task_id}/pause` | Pausar o cronômetro da tarefa |
| POST | `/api/timer/{task_id}/resume` | Retomar o cronômetro da tarefa |
| POST | `/api/timer/{task_id}/stop` | Parar o cronômetro da tarefa e registrar as horas |
| DELETE | `/api/timer/{task_id}` | Descartar o cronômetro da tarefa |

Os formatos dos campos e exemplos de requisição estão disponíveis na documentação interativa da API em execução.

## Pendências

- Ampliar a modularização conforme novas telas e integrações forem adicionadas.

A versão atual não possui autenticação, gestão de equipes ou configuração de produção. Seu uso previsto é local e pessoal.

## Autor

Thiago Rocha
