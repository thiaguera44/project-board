# Estrutura do backend



`app/main.py` cria a aplicação, registra os roteadores e serve a interface desktop.

Os endereços da API foram preservados. As funções públicas continuam disponíveis

em `main` para compatibilidade com os testes e chamadas existentes.



- `database.py`: configuração compartilhada do SQLite, anexos e credenciais.

- `migrations.py`: compatibilidade do esquema durante a inicialização; migrações

  versionadas serão tratadas na próxima etapa.

- `serialization.py`: conversão de modelos para respostas.

- `backup_files.py`: preparação e recuperação dos arquivos na restauração.

- `routers/workspace.py`: quadro, perfil e aparência.

- `routers/projects.py`: projetos e arquivamento.

- `routers/tasks.py`: tarefas, dependências e recorrências.

- `routers/task_details.py`: checklist, anotações e anexos.

- `routers/labels.py`: etiquetas.

- `routers/time_entries.py`: horas e cronômetros.

- `routers/desktop_window.py`: abrir e fechar o cronômetro fixo a partir de outro programa do computador.

- `routers/backup.py`: exportação, validação e restauração.




Os roteadores acessam a mesma configuração de banco. Os testes substituem

`database.engine` por um banco em memória e usam diretórios temporários para arquivos.



## Atualizações do banco



A inicialização aplica as migrações pendentes em uma transação explícita.

`schema_migrations` registra número, nome e data da versão. Falhas revertem a

atualização; versões desconhecidas impedem a abertura por um aplicativo antigo.

Novas mudanças devem ser acrescentadas a `MIGRATIONS`, sem editar versões já aplicadas.



As referências são protegidas por triggers SQLite, sem reconstruir as tabelas

existentes. Novas inserções e alterações não podem apontar para projetos, tarefas

ou etiquetas inexistentes. Projetos com tarefas não podem ser excluídos; excluir

uma tarefa ou etiqueta remove seus vínculos dependentes. A API continua responsável

pela remoção dos arquivos de anexos e pelas regras de ciclos e cronômetros.



Horas e histórico são registros independentes preservados após excluir tarefas.

Registros órfãos de bancos antigos também são preservados, sem correção silenciosa.

A restauração insere projetos e tarefas antes dos respectivos vínculos.


## Preferências da interface

`GET/PUT /api/preferences` preserva página, filtros, menu recolhido, visualização
do calendário e seções do editor no SQLite. As escolhas são locais à instalação,
compartilhadas entre seus usuários e ficam fora do backup de trabalho.
