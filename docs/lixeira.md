# Lixeira e recuperação

Exclusões de tarefas, de projetos vazios e remoções de importações Runrun.it
enviam os itens para a lixeira. Projetos com tarefas continuam protegidos:
primeiro transfira ou remova suas tarefas. Cronômetros devem ser parados ou
descartados antes da remoção.

Na página **Lixeira**, use **Recuperar** para restaurar o item. É necessário
recuperar o projeto antes de restaurar suas tarefas. Se o projeto estiver
arquivado, restaure-o na página Arquivados.

A recuperação preserva o identificador da tarefa, campos, vínculo Runrun.it,
checklist, anotações e anexos. Etiquetas removidas e dependências cujas tarefas
não existem ou que criariam um ciclo são ignoradas, com aviso na interface.
Os identificadores de novos itens não reutilizam os reservados pela lixeira
nem os de tarefas que ainda possuem horas registradas.

**Excluir definitivamente** exige confirmação na interface e remove os anexos.
Horas e histórico permanecem independentes e são preservados.

Os backups incluem a lixeira e seus anexos. Backups antigos, sem esse campo,
continuam aceitos e representam uma lixeira vazia. Exclusões realizadas antes
desta funcionalidade só podem ser recuperadas de um backup anterior.

API: `GET /api/trash`, `POST /api/trash/{id}/restore`, `DELETE /api/trash/{id}`.
