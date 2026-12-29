# Integração com Jira Cloud

## Configuração e conta

Em Integrações, expanda Configurar conexão no cartão Jira Cloud. Informe o site
`https://ionsistemas.atlassian.net`, seu e-mail Atlassian e um token de API sem
escopos, depois clique Testar e salvar conexão. Tokens com escopos e OAuth usam
outro fluxo e não estão implementados. O envio real de horas foi confirmado pelo usuário.

Credenciais ficam separadas do banco, protegidas pelo usuário do Windows (DPAPI).
Não entram no backup nem no Git. Desconectar remove as credenciais locais e
preserva os vínculos. Esta conexão é destinada ao uso pessoal interno.

Em Responsável e conta Jira, escolha um responsável local padrão ou use seu
perfil do board. Esse nome só preenche importações sem responsável no Jira.
Os worklogs são sempre registrados pela conta Atlassian conectada.

## Importação com revisão

A organização usa projetos e tarefas do Jira como fonte da integração.
Busque o projeto por nome, chave ou **responsável do projeto** (o líder do projeto
no Jira) e diga o que trazer antes de preparar a prévia:

- **Responsável:** qualquer pessoa, você, sem responsável ou alguém buscado pelo
  nome entre as pessoas atribuíveis do projeto (`/user/assignable/search`).
- **Épicos escolhidos** (padrão): **Listar épicos** traz só os épicos do projeto
  (pelo tipo de hierarquia 1), filtrados pelo responsável do épico e por texto.
  Marque os épicos desejados; a prévia traz cada épico e suas tarefas filhas, sem
  limite, porque os épicos já delimitam o tamanho. Opcionalmente, só as tarefas do
  mesmo responsável. Épicos já importados aparecem marcados como tal.
- **Tarefas filtradas:** tarefas do projeto pelo responsável, tipo e período de
  atualização (7, 30 ou 90 dias), com as 300 mais recentes por padrão.

Todos os filtros entram no JQL enviado ao Jira (`project`, `parent`, `assignee`,
`issuetype`, `updated`, `statusCategory`), então só os itens necessários são
baixados. Valores de responsável, tipo e épico são validados antes de compor o JQL.
A consulta de importação percorre todas as páginas; não importa uma lista truncada.
Consultas acima de 10.000 tarefas ou paginação repetida são recusadas.

Novas tarefas recebem título, status, prazo, estimativa, responsável e prioridade.
Nas existentes, selecione quais campos atualizar. Checklist, comentários,
anexos, etiquetas, dependências e horas locais são preservados. A comparação
usa a última versão importada para distinguir alterações locais de remotas.
Alterações locais são preservadas por padrão. A opção Substituir alterações
locais permite aplicar os campos selecionados após revisar as diferenças.

Sem mapeamento, as categorias Jira são convertidas em A fazer, Fazendo e
Concluído. Prioridades padrão 1–5 viram Crítica, Alta, Média, Baixa e Baixa;
prioridades personalizadas usam Média. A estimativa original vira horas.
Datas incompatíveis com recorrência não são aplicadas. Conclusões com dependências
pendentes ou recorrência são deixadas para o fluxo local de conclusão.

O projeto local é associado ao projeto Jira por site e chave. Reimportações
atualizam a tarefa importada, preservando seu identificador. Arquivadas ou na
lixeira precisam ser restauradas antes de reimportar. Cada importação/remoção
cria um backup prévio em automatic_backups, mantendo as últimas dez cópias Jira.

Remover importação move somente tarefas de origem importada para a lixeira.
Horas e vínculos manuais são preservados. Projetos importados vazios também
vão à lixeira; restaure o projeto antes das tarefas. Cronômetros ativos impedem
a remoção. Restaurar uma tarefa recupera seu vínculo Jira.

## Vínculos e busca

Na edição de uma tarefa, expanda Jira. Informe diretamente uma chave como
ION-123 ou abra Buscar uma tarefa no Jira, selecione o projeto e busque por
nome ou chave. Resultados são paginados na tela; buscas remotas mostram até
100 tarefas e pedem refinamento quando há mais resultados.

Várias tarefas locais podem apontar para o mesmo item Jira. Kanban e tabela
mostram identificação de importação ou vínculo manual. Vínculos também são
registrados no histórico da tarefa. Desvincular não exclui dados remotos.

## Horas

Envie um registro, todas as horas da tarefa ou as pendentes na página Integrações.
O painel global tem busca, filtro de situação, período e tentativa de falhas.
Pode-se ativar o envio automático do novo registro ao finalizar um cronômetro;
a opção começa desativada e não envia o histórico acumulado ao ser ligada.
Registros manuais permanecem disponíveis para revisão e envio.

São enviados segundos, data e observação como worklog da conta conectada.
A estimativa restante é preservada. A data usa o fuso salvo; registros manuais
com data são armazenados às 12:00 UTC pelo board. O quadro inclui Horas pendentes no Jira nos filtros salvos.

Envios confirmados não se repetem. Rejeições explícitas permitem tentar novamente.
Falhas de rede ou respostas ambíguas aparecem como Conferir no Jira e bloqueiam
repetição. Use Conferir envio no Jira: o app busca a referência única enviada no
worklog e confirma somente uma correspondência exata. Registros antigos sem
referência apresentam candidatos por duração, data e observação para revisão
manual; sem confirmação o bloqueio permanece. Conferir não envia novas horas.
Registros enviados
ou incertos não podem ser editados localmente. Excluir horas locais não exclui
o worklog remoto. O histórico da integração mantém as últimas cem operações.

## Status (nos dois sentidos)

Desde a 1.15 não há tela de mapeamento. O status do Jira fica em cada tarefa
vinculada e em cada projeto ligado a um épico:

- **"Status Jira" no cartão** (Kanban e cartão do projeto) mostra o status atual
  no Jira. Ao clicar, aparecem só os status para os quais o item pode ir pelo
  workflow e que correspondem à coluna do cartão. A escolha é enviada na hora.
- **Na Lista de tarefas**, ele aparece na coluna Status, abaixo do status local
  das tarefas vinculadas, e funciona do mesmo jeito.
- **No formulário da tarefa ou do projeto**, o campo "Status Jira" acompanha o
  status escolhido no formulário e é enviado ao salvar.
- **Correspondência entre status e colunas:** pela categoria do Jira (a fazer,
  em andamento, concluído). Entre os status "em andamento", os que têm nome de
  espera ("Aguardando…", "Paralisado", "Bloqueado", "Pendente"…) vão para
  Em aguardo e os demais para Fazendo / Em andamento. Se o workflow não tiver
  nenhum status de espera, Em aguardo oferece os status em andamento.
- **A escolha é lembrada** por projeto Jira e por coluna. Na próxima vez que um
  cartão daquele projeto for para a mesma coluna, esse status é usado.

Ao mover o cartão (ou mudar o status do projeto), com "Enviar ao Jira ao mover o
cartão ou mudar o status do projeto" ligado (padrão, na aba **Status**):

1. se o status atual no Jira já corresponde à nova coluna, nada é enviado;
2. senão, vai o status lembrado para a coluna ou, se houver um só compatível, esse;
3. com mais de uma opção e nada lembrado, o cartão mostra "Escolher status Jira".

"Sincronizar status agora" aplica as mesmas regras a todas as tarefas e projetos
vinculados. Escolhas feitas na tela de mapeamento das versões 1.13 e 1.14
continuam valendo como escolhas lembradas.

As mudanças do Jira chegam ao abrir o app e a cada 15 minutos ("Sincronizar
automaticamente" no resumo do Jira). Para tarefas importadas, todos os campos
seguem a revisão de conflitos; para tarefas vinculadas à mão, só o status. O app
guarda o último ponto em comum de cada item: se só o Jira mudou, aplica aqui; se
os dois lados mudaram, o item aparece em "No Jira → Aqui" para escolher "Usar o
do Jira" ou "Manter o daqui" (para projetos, "Manter o daqui" reenvia o status
ao épico quando o envio está ligado). Um status enviado ao Jira vira o novo
ponto em comum, então não volta como conflito enquanto o item continuar nele.

O app consulta as transições disponíveis de cada item: workflows podem impedir um
destino ou exigir campos adicionais. Nesses casos, o erro é exibido e a ação deve
ser concluída no Jira. A alteração local é mantida. Tarefas locais que
compartilham um item precisam estar no mesmo status para sincronizar. A ordem dos
cartões dentro de uma coluna continua só local.

## Backup e validação

Vínculos, origem, snapshots, projetos associados, preferências e histórico Jira
entram no backup. Restaurar preserva o controle de envios já existente neste
computador para evitar repetição. Restaurar não desfaz worklogs no Jira. Para
migrar de computador, use um backup atualizado; cópias anteriores ao envio não
conhecem as horas enviadas posteriormente.

Os refinamentos foram verificados com API simulada e prévia local isolada.
Permissões e workflows dos novos recursos ainda dependem do teste na conta real.

## Épicos e hierarquia

A importação oferece a opção **Criar um projeto local para cada épico**. Quando ativada, o épico selecionado vira um projeto no Project Board e suas tarefas filhas são agrupadas nele. Tarefas sem um épico identificável permanecem no projeto Jira geral. Se uma tarefa já tiver sido importada, ela é movida para o projeto do épico sem recriar o registro nem perder horas, checklist, comentários ou anexos.

A busca e a prévia de importação consultam também o tipo do item e seu pai no
Jira. A interface mostra a referência do pai e permite filtrar a prévia por
épico/pai ou por tipo de item. A importação continua usando o projeto local já
associado e não move tarefas existentes automaticamente. Essa escolha preserva
os vínculos, horas e organização local enquanto a hierarquia é revisada.

## Documentação consultada

- https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/
- https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-worklogs/
- https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/
- https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-projects/
- https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/

## Central e revisão diária

Sincronizações reúne o histórico local do Jira. Revisão diária permite
selecionar horas por data e enviá-las ao Jira. Envios,
importações e conferências executam em segundo plano, com fila e progresso.
O painel de operações recentes pode ser expandido em qualquer tela.
O histórico de jobs é local e não integra o backup de dados de trabalho.
