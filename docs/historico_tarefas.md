# Histórico das tarefas

Na edição de uma tarefa, expanda **Histórico da tarefa** para consultar alterações,
buscar por campo, nome ou valor e filtrar por período. A lista tem paginação.

Registra criação ou recuperação, exclusão e alterações de título, projeto, status,
prioridade, responsável, prazo, estimativa, arquivamento, recorrência, etiquetas,
dependências e vínculo com o Runrun.it. As mudanças feitas pela integração também
são registradas. O nome apresentado corresponde ao perfil local no momento da
alteração, não a uma autenticação individual.

Os eventos são salvos na mesma transação da alteração. Salvar sem alterações não
cria um evento. O histórico é vinculado ao identificador da tarefa e permanece
após exclusão e recuperação, sem misturar tarefas com títulos iguais.

Incluído nos backups manuais e automáticos. Restaurar um backup substitui o
histórico pelo conteúdo daquele arquivo, sem gerar eventos artificiais. Backups
anteriores continuam compatíveis, mas não contêm este novo histórico.

O registro começa nesta atualização: movimentações antigas permanecem na página
Histórico; não é possível reconstruir com segurança os valores antigos nem
associar essas movimentações por título. Comentários, anexos e registros de horas
continuam nas suas respectivas seções e não integram esta lista de alterações.
