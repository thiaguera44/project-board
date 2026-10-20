# Otimização da integração Runrun.it

## Consultas remotas

- Quadros, projetos, usuários e etapas são reutilizados por até 120 segundos.
- O cache fica apenas em memória, é limitado a 128 entradas e é separado por
  endereço da API e resumo criptográfico das credenciais. Reiniciar o aplicativo
  elimina o cache. As credenciais não são gravadas nele.
- `GET /api/integrations/runrunit/boards?refresh=true` força a atualização dos
  quadros. O botão **Atualizar quadros** usa essa opção.
- A primeira descoberta de quadros ainda percorre tarefas. O cache reduz as
  consultas seguintes, mas não elimina o custo da primeira busca.
- Tarefas são consultadas novamente na prévia e na confirmação da importação.
  Não há cache de tarefas, nem repetição automática de envios de horas.
- Uma resposta inválida ou uma consulta com 100 páginas cheias gera erro,
  em vez de apresentar uma lista incompleta como se estivesse completa.

## Banco e interface

A consulta de horas usa uma junção entre horas e tarefas. Os indicadores carregam
as tarefas uma única vez. A contagem de vínculos e o agrupamento da prévia usam
uma passagem pelos registros, evitando buscas e cópias repetidas.

A interface informa a operação em andamento e impede trocar o quadro enquanto
a prévia está sendo preparada. Respostas de etapas de um quadro anteriormente
selecionado são ignoradas. Atualizar as credenciais mantém uma referência estável
ao formulário, permitindo limpá-lo após concluir a conexão.

Os indicadores são mensagens de andamento, sem percentual ou cancelamento.
Os testes usam respostas simuladas; esta etapa não faz envios à conta real.

Referência consultada: [documentação oficial da API](https://runrun.it/api/documentation).
