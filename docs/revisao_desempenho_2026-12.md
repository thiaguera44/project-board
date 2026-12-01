# Revisão de confiabilidade e desempenho — dezembro de 2026

Este documento explica o que mudou, por que mudou e como validar. Ele complementa o
`CHANGELOG.md` com o raciocínio técnico de cada decisão.

## 1. Dados corretos

### Dia local das horas (`entries.work_date`)

**Problema.** Os horários são gravados em UTC (o que é correto), mas os relatórios e a
revisão diária agrupavam pelo texto `created_at[:10]`, ou seja, pelo **dia UTC**. Em
São Paulo (UTC-3), um cronômetro parado às 22h30 de 01/12 vira `2026-12-02T01:30Z` e era
contado em 02/12.

**Solução.** Guardar, junto com o horário em UTC, o dia local de trabalho em
`work_date`. É o mesmo princípio de um ERP que separa "data/hora do evento" de
"data de competência": cada uma responde a uma pergunta diferente.

- Cronômetro: `work_date` = dia local do **início** da sessão.
- Lançamento manual: `work_date` = data informada no formulário (ou hoje).
- Migração 12: converte os registros existentes do dia UTC para o dia local.
- Frontend: `entryDay()` / `reportDay()` usam `work_date` e só recorrem ao texto antigo
  quando o campo não existe.

### Sessões do cronômetro (`started_at`, `finished_at`)

`active_timer.started_at` é reiniciado a cada retomada (é ele que permite não contar
o tempo pausado). Por isso foi criado `session_started_at`, que guarda o primeiro início.
Ao parar, o registro de horas recebe `started_at` (início real) e `finished_at`.
O envio ao Jira passou a usar o início real como `started` do worklog. A conferência de
envios antigos continua igual, porque compara com `requested_started`, gravado no envio.

### Conclusão das tarefas

- `tasks.completed_at` é preenchido por um evento do SQLAlchemy (`before_insert` /
  `before_update`), e não por uma rota específica. Assim, vale para o Kanban, o formulário,
  a importação do Jira e qualquer alteração futura. Esse mecanismo equivale a uma trigger
  `BEFORE UPDATE` no Oracle, só que na camada da aplicação.
- Concluir uma tarefa com o cronômetro ativo para o cronômetro e registra as horas na
  mesma transação (`finish_timer`). Ou tudo é gravado, ou nada é.
- Na migração, as tarefas já concluídas recebem a data da última mudança para
  "Concluído" encontrada no histórico.

## 2. Desempenho

| Ponto | Antes | Depois |
|---|---|---|
| Concorrência no SQLite | modo `DELETE`, sem espera | `WAL` + `busy_timeout=5000` + `synchronous=NORMAL` |
| Montagem do `/api/board` | etiquetas e dependências percorridas para cada tarefa (T × L) | agrupadas uma vez em dicionários (T + L) |
| Tamanho da resposta | JSON sem compressão | gzip a partir de 2 KB |
| Depois de cada ação | `/board` + `/profile` + `/settings` | só `/board` |
| Mover um cartão | esperava a ida e volta ao servidor | atualização otimista, revertida em caso de erro |
| Horas por tarefa, checklist etc. | `filter` na lista inteira a cada cartão (T × E) | `Map` montado uma vez por carga (`useBoardIndex`) |
| Cronômetros | consulta a cada 2,5 s mesmo minimizado | pausa com a janela oculta (`useTimerSync` e `timer.html`) |
| Primeira abertura | todas as páginas no pacote inicial | Jira, Relatórios, Calendário, Sincronizações, Revisão diária e Lixeira sob demanda |
| Anexos | base64 em JSON (+33% e arquivo inteiro na memória) | corpo binário gravado em disco em partes (`/attachments/upload`) |

**Sobre o WAL.** No modo padrão, quem grava bloqueia quem lê. Com WAL, as gravações vão
para um arquivo de log (`-wal`) e as leituras continuam no arquivo principal. Isso evita
o erro "database is locked" quando o backup automático, a fila do Jira e a tela trabalham
ao mesmo tempo. É uma ideia parecida com a leitura consistente do Oracle (undo).

## 3. Organização

- **Runrun.it:** as colunas eram `NOT NULL` sem valor padrão no banco, então não bastava
  removê-las do código: novas tarefas falhariam ao serem inseridas. A migração 12 copia os
  valores ainda existentes para `legacy_runrun_archive` (formato JSON por registro) e
  remove as colunas com `ALTER TABLE ... DROP COLUMN`. As tabelas antigas
  `runrunit_*` foram mantidas no banco, só deixaram de ser usadas.
- **Histórico:** `history` (só status) e `task_activity` (todos os campos) eram gravados
  juntos. Agora só `task_activity` é gravado, e a tela Histórico lê as mudanças de status
  dela, mais as linhas antigas de `history` que não têm correspondente (`movements()` em
  `routers/workspace.py`).
- **Ordem do Kanban:** coluna `tasks.position` e rota `PUT /api/tasks/order`. A ordem que
  estava no `localStorage` é enviada uma vez ao banco e removida do navegador.
- **`.gitignore`:** `ProjectBoard.spec` deixou de ser ignorado, porque é a receita do executável.

## 4. Como validar

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests          # 107 testes, incluindo tests/test_improvements.py

cd ..\frontend
npm test                        # typecheck + regras + testes de interface
npm run build                   # gera frontend/dist, usado pela API e pelo executável
```

Antes de abrir a versão nova com seus dados reais, faça um backup pelo aplicativo
(Configurações → Backup). A migração é transacional: se algo falhar, nada é alterado.

## 5. O que ficou para uma próxima etapa (e por quê)

- **Dividir o `/api/board` em consultas sob demanda** (horas por período, detalhes ao abrir
  a tarefa). Isso muda o contrato de várias telas. Para o volume de uso pessoal, os ganhos
  acima (gzip, menos consultas, agrupamento) resolvem a maior parte do custo.
- **Unificar os três arquivos CSS.** Exige revisão visual tela a tela para não alterar a
  identidade visual.
- **Formatador automático (Prettier/Ruff).** Reformatar tudo de uma vez gera uma diferença
  enorme e esconde as mudanças reais. Vale fazer em um commit separado.
- **Backup automático sem anexos em base64.** Mudar o formato exigiria manter a
  compatibilidade com os backups atuais. Fica como melhoria própria.
- **Dividir mais o `App.tsx`.** Foram extraídos `useBoardIndex` e `useTimerSync`. O restante
  pode seguir o mesmo padrão (`useTaskDetails`, `useBackup`).
