# João RunIt

Aplicativo de gerenciamento de projetos, tarefas e horas, com integração ao Jira Cloud, desenvolvido por Thiago Rocha para uso pessoal e estudo de desenvolvimento de software. O repositório mantém o nome original, `project-board`.

## Objetivo

Organizar projetos de trabalho com um quadro Kanban, controle de horas, acompanhamento de prazos e envio de horas e status ao Jira. O projeto também funciona como laboratório de aprendizado de desenvolvimento de software.

## Estado atual

Aplicativo de desktop para Windows, com instalador e atualização automática pelas [Releases do GitHub](https://github.com/thiaguera44/project-board/releases). Os dados ficam no próprio computador, em SQLite. As mudanças de cada versão estão no [CHANGELOG](CHANGELOG.md).

## Tecnologias

- **Backend:** Python, FastAPI, SQLAlchemy e SQLite.
- **Frontend:** React, TypeScript, Vite e Lucide React (ícones).
- **Desktop:** pywebview (WebView2), PyInstaller e Inno Setup (instalador).
- **Testes:** unittest no backend; Vitest e React Testing Library na interface.

## Telas

| Área | O que reúne |
|---|---|
| **Hoje** | Horas do dia, tarefas em andamento, horas pendentes de envio ao Jira e prazos dos próximos 7 dias |
| **Tarefas** | Quadro Kanban e Lista |
| **Horas** | Lançamentos e Fim do dia (conferir, completar e enviar as horas) |
| **Projetos** | Projetos e Relatórios |
| **Jira** | Conexão e importação; Envios e status |
| **Configurações** | Arquivados, Lixeira e Personalizar |

## Funcionalidades disponíveis

### Projetos e tarefas

- Cadastro, edição, arquivamento e exclusão de projetos e tarefas, inclusive exclusão de vários projetos de uma vez.
- Lixeira para recuperar tarefas e projetos excluídos ([detalhes](docs/lixeira.md)).
- Kanban com os status A fazer, Fazendo, Em aguardo e Concluído, com arrastar e soltar, ordem manual e limite opcional na coluna Fazendo.
- Tarefas com projeto, responsável, prioridade, prazo e tempo estimado; histórico de alterações dentro de cada tarefa.
- Filtros por projeto, prioridade e status, atalhos como Minhas, Atrasadas, Vencem em 7 dias e Horas pendentes no Jira, e [filtros salvos](docs/filtros_salvos.md).
- Busca rápida (**Ctrl+K**) para ir a qualquer tela, tarefa ou projeto e criar itens.

### Horas

- Registro manual de tempo com data e observação.
- Cronômetros simultâneos em tarefas diferentes, com pausa, retomada, parada para registrar e descarte. O tempo pausado não entra no registro.
- Cronômetro fixo na tela: barra compacta que fica por cima das outras janelas no aplicativo desktop.
- Relatórios por período e projeto com estimado versus realizado, atrasos e produtividade diária, com exportação em CSV (compatível com Excel) e PDF.

### Jira Cloud

- Importação de épicos e tarefas com filtros, prévia e tratamento de conflitos.
- Vínculo de tarefas locais com itens do Jira e envio de horas, individual ou em lote.
- Status nos dois sentidos, para tarefas e para projetos ligados a épicos.

Configuração, regras e limites estão em [docs/jira.md](docs/jira.md).

### Aplicativo

- Cinco paletas de cores, modos claro e escuro e visuais Tech e Clássico.
- Notificações do Windows para prazos, atrasos e cronômetros possivelmente esquecidos, enquanto o aplicativo estiver aberto ou minimizado.
- Backup completo em JSON, restauração com validação e [backup automático](docs/backup_automatico.md).
- Aviso de nova versão com o resumo das mudanças, download e instalação pelo próprio aplicativo.

### Recursos fora da interface

Etiquetas, dependências, recorrência, checklist, anexos e anotações saíram do formulário de tarefa na versão 1.4.0. Os dados existentes são preservados, continuam nos backups e as regras seguem valendo na API. O calendário deu lugar ao filtro **Vencem em 7 dias**.

## Como executar no Windows (PowerShell)

### Aplicativo de desktop

Baixe `JoaoRunIt-Setup.exe` na [versão mais recente](https://github.com/thiaguera44/project-board/releases/latest) e execute. A instalação é por usuário, sem senha de administrador. Como o instalador não tem assinatura digital, o Windows pode mostrar um alerta na primeira vez; veja [docs/instalador.md](docs/instalador.md).

Não é necessário ter Python ou Node.js. Os dados ficam em `%LOCALAPPDATA%\Project Board\project_board.db` (a pasta manteve o nome antigo) e são preservados ao atualizar ou reinstalar.

Na primeira abertura, informe seu nome de exibição. Depois, clique no cartão do perfil na barra lateral ou no avatar do topo para alterá-lo. O nome fica salvo no banco local; mudar o perfil não altera o responsável das tarefas existentes. O perfil identifica quem usa esta instalação, sem criar contas ou separar os dados por pessoa.

### Gerar uma versão a partir do código

Instale Python, Node.js e npm; crie o ambiente virtual e instale as dependências do frontend conforme a seção abaixo. Depois, feche o João RunIt e clique duas vezes em `atualizar-app.cmd`, na raiz do projeto. O script:

1. copia os dados atuais para `%LOCALAPPDATA%\Project Board\backup-antes-da-atualizacao\<data-hora>`;
2. roda os testes do backend, do frontend e da interface (para na primeira falha);
3. compila o frontend e gera o aplicativo em `dist\JoaoRunIt\`;
4. gera o instalador `dist\instalador\JoaoRunIt-Setup.exe` e atualiza a instalação deste computador, se houver.

O registro completo fica em `atualizacao.log`. Ao abrir a nova versão, o banco é atualizado automaticamente. Para publicar a versão, siga [docs/instalador.md](docs/instalador.md).

### Execução para desenvolvimento

#### Pré-requisitos

Tenha Python 3.12 ou mais recente e Node.js com npm. Os testes da interface exigem Node.js 22 (22.22.2 ou mais recente) ou 24 (24.15.0 ou mais recente).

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

Acesse o [João RunIt](http://127.0.0.1:5173/). O Vite encaminha as chamadas `/api` para a API na porta 8000. Ambos os servidores precisam estar em execução.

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
4. Inicie o cronômetro no cartão ou registre o tempo trabalhado manualmente.
5. Acompanhe o dia em **Hoje** e os totais em **Projetos › Relatórios**.
6. Se usa o Jira, conecte sua conta na área **Jira** para importar tarefas e enviar horas.

Uma instalação com banco novo começa vazia. Os projetos e registros simulados usados durante os testes pertencem ao banco local, não são dados carregados automaticamente.

## Regras e limites atuais

- Minutos aceitos nos formulários: de 0 a 59, com horas e minutos inteiros.
- Cada registro de trabalho na interface deve ter entre 1 minuto e 24 horas.
- Os cronômetros em andamento continuam contando enquanto o aplicativo está fechado; os pausados permanecem congelados. Cada tarefa pode ter um cronômetro, e várias tarefas podem ser cronometradas ao mesmo tempo. Ao parar um deles, seu tempo é arredondado ao minuto mais próximo, com mínimo de 1 minuto, e aparece em **Horas › Lançamentos** com a observação `Cronômetro`. O registro guarda o início real da sessão (mesmo após pausas) e o momento em que parou.
- **Fixar na tela** abre a barra do cronômetro acima das demais janelas. Ela permite pausar e retomar; a seta abre a lista com as opções de parar e registrar ou descartar.
- Ao concluir uma tarefa (inclusive arrastando-a para **Concluído**), um cronômetro em andamento é parado automaticamente e suas horas são registradas; a tarefa passa a ter data de conclusão, que é limpa se ela for reaberta.
- As horas pertencem ao dia local em que o trabalho foi feito (campo `work_date`). Assim, um cronômetro iniciado às 22h30 não aparece no dia seguinte nos relatórios e na revisão diária. Os horários continuam armazenados em UTC.
- Projetos têm status (planejado, em andamento, em aguardo, concluído), prioridade, início e prazo. Um projeto com prazo vencido e não concluído aparece como atrasado.
- O cartão mostra o tempo realizado sobre a estimativa: verde, âmbar a partir de 80% e vermelho quando passa da estimativa.
- Em **Personalizar** é possível definir um limite para a coluna **Fazendo** (0 = sem limite) e após quantas horas um cronômetro ligado é sinalizado como possivelmente esquecido (padrão 3 h; 0 desliga). Vários cronômetros podem continuar rodando ao mesmo tempo.
- Atalhos: **Ctrl+K** busca rápida, **N** nova tarefa, **/** busca, **T** cronômetro da tarefa em foco, **?** lista de atalhos.
- A ordem manual dos cartões no Kanban fica salva no banco e acompanha backups e restaurações.
- Estimativas podem ser zero e têm limite de 100.000 horas.
- A API e o banco ainda armazenam horas decimais; a conversão é feita pelo frontend. Por exemplo, 1h 30min corresponde a `1.5` na API. Valores existentes são exibidos com arredondamento ao minuto mais próximo.
- Uma tarefa é atrasada quando tem prazo anterior à data atual e não está concluída.
- Uma tarefa recorrente precisa ter prazo. Ao concluí-la, o sistema cria a próxima ocorrência em **A fazer**, preserva seus dados e reinicia os itens do checklist. A data final, quando informada, limita a criação de novas ocorrências.
- Excluir uma tarefa ou um projeto com suas tarefas move os itens para a **Lixeira**, de onde podem ser restaurados. Tarefas com cronômetro ligado não podem ser excluídas.
- Excluir uma tarefa preserva os registros de horas.
- Horas já enviadas ao Jira, ou com envio não confirmado, não podem ser editadas. Podem ser excluídas aqui, mas a exclusão não remove as horas do Jira; a confirmação avisa quando isso acontece.
- Mudanças de status e dos demais campos ficam no histórico dentro de cada tarefa.

## Dados e estrutura

Na execução para desenvolvimento, o banco `backend/project_board.db` é criado automaticamente na primeira inicialização da API. No aplicativo de desktop, o banco fica em `%LOCALAPPDATA%\Project Board\project_board.db`. Para fazer uma cópia de segurança simples, encerre a API ou o aplicativo antes de copiar esse arquivo. O banco usa o modo WAL: com o aplicativo aberto existem também os arquivos `project_board.db-wal` e `-shm`, que são incorporados ao banco quando ele é fechado. Prefira o backup pelo próprio aplicativo.

```text
project-board/
├── backend/
│   ├── app/main.py             # Inicialização da API e registro das rotas
│   ├── app/routers/            # Rotas por assunto (tarefas, horas, Jira, backup...)
│   ├── app/models.py           # Modelos e índices do banco de dados
│   ├── app/migrations.py       # Atualização automática do banco
│   ├── app/schemas.py          # Validação das entradas e dos backups
│   ├── app/task_rules.py       # Regras de recorrência e dependências
│   ├── app/jira*.py            # Cliente e regras da integração com o Jira
│   ├── app/notifications.py    # Regras dos alertas do Windows
│   ├── tests/                  # Testes do backend
│   └── requirements*.txt       # Dependências Python
├── frontend/
│   ├── public/timer.html       # Barra do cronômetro fixo na tela
│   ├── src/
│   │   ├── App.tsx             # Estado e composição das telas
│   │   ├── AppSidebar.tsx      # Áreas e navegação
│   │   ├── TodayPage.tsx       # Tela Hoje
│   │   ├── KanbanTaskCard.tsx  # Cartão das tarefas no Kanban
│   │   ├── ActivityPages.tsx   # Lançamentos de horas
│   │   ├── DailyTimeReview.tsx # Fim do dia
│   │   ├── Jira*.tsx           # Telas e componentes do Jira
│   │   ├── api.ts              # Comunicação centralizada com a API
│   │   └── *.css               # Estilos (tech.css é o visual padrão)
│   └── tests/                  # Testes das regras e da interface
├── desktop.py                  # Janela do aplicativo no Windows
├── updater.py                  # Versão atual e atualização automática
├── installer/                  # Instalador (Inno Setup)
├── atualizar-app.cmd           # Testa, compila e gera o instalador
├── docs/                       # Documentação por assunto
├── DESIGN.md                   # Sistema visual
└── CHANGELOG.md
```

## API disponível

Principais rotas. A lista completa, incluindo as do Jira (`/api/integrations/jira`) e das sincronizações (`/api/sync`), está na documentação interativa.

| Método | Caminho | Finalidade |
|---|---|---|
| GET | `/` | Identificação da API |
| GET | `/api/board` | Consultar projetos, tarefas, horas e histórico |
| GET | `/api/profile` | Consultar o nome de exibição |
| PUT | `/api/profile` | Atualizar o nome de exibição |
| GET | `/api/settings` | Consultar paleta, aparência, notificações e limites |
| PUT | `/api/settings` | Atualizar paleta, aparência, notificações e limites |
| GET | `/api/backup` | Exportar uma cópia completa dos dados |
| POST | `/api/backup/restore` | Validar e restaurar uma cópia completa dos dados |
| POST | `/api/projects/{project_id}/archive` | Arquivar um projeto e ocultar suas tarefas |
| POST | `/api/projects/{project_id}/restore` | Restaurar um projeto arquivado |
| POST | `/api/projects` | Criar projeto |
| PUT | `/api/projects/{project_id}` | Atualizar projeto |
| DELETE | `/api/projects/{project_id}` | Mover um projeto sem tarefas para a lixeira |
| DELETE | `/api/projects/{project_id}/with-tasks` | Mover um projeto e suas tarefas para a lixeira |
| POST | `/api/projects/bulk-delete` | Mover vários projetos e suas tarefas para a lixeira |
| POST | `/api/tasks` | Criar tarefa |
| PUT | `/api/tasks/order` | Salvar a ordem manual dos cartões do Kanban |
| PUT | `/api/tasks/{task_id}` | Atualizar tarefa e registrar mudança de status |
| DELETE | `/api/tasks/{task_id}` | Mover tarefa para a lixeira |
| GET | `/api/trash` | Consultar a lixeira |
| POST | `/api/trash/{item_id}/restore` | Recuperar um item da lixeira |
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
| GET | `/api/desktop/timer-window` | Saber se o cronômetro fixo está aberto (só no aplicativo desktop) |
| POST | `/api/desktop/timer-window` | Abrir ou trazer de volta o cronômetro fixo |
| DELETE | `/api/desktop/timer-window` | Fechar o cronômetro fixo |

Os formatos dos campos e exemplos de requisição estão disponíveis na documentação interativa da API em execução.

## Limites do projeto

A versão atual não possui autenticação, gestão de equipes ou configuração de produção. Seu uso previsto é local e pessoal.

## Autor

Thiago Rocha
