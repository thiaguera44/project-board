# Versão 1.2.0 — pronta para teste

Executável: `dist/ProjectBoard.exe`. Publicação no GitHub aguardando validação dos
novos fluxos nas contas reais, conforme a sequência combinada.

## Novidades

- Testes automatizados da interface e proteção de rascunhos, foco e cronômetros.
- Conferência de envios Jira incertos por referência única ou revisão manual.
- Central de sincronização Jira e Runrun.it com filtros e histórico local.
- Operações em segundo plano com progresso e resultados individuais.
- Revisão diária de horas com envio seletivo para cada integração.
- Edição em painel lateral e janelas de detalhes para tarefas.
- Mais tarefas e Mostrar menos no Kanban e na tabela de tarefas/prazos.
- Melhorias acumuladas de Jira, calendário, backup, lixeira e estrutura interna.

- Navegação agrupada com favoritos, cartões e Dashboard personalizáveis.
- Densidade ajustável, filtros em janela, confirmações discretas e layout responsivo.

## Validação realizada

- 102 testes backend, 11 testes de regras frontend e 23 cenários da interface.
- Compilação de tipos, interface e executável concluídas.
- Prévia visual das telas com dados fictícios em banco separado.
- Módulos, versão e arquivos da interface conferidos no pacote gerado.
- Os testes não enviaram horas para contas reais.

## Teste funcional pendente

1. Abrir o executável atualizado pelo atalho habitual.
2. Consultar Sincronizações e conferir as pendências das duas integrações.
3. Em Revisão diária, escolher uma data com horas e conferir os totais.
4. Selecionar um registro que realmente deva ser enviado; conferir o destino
   na confirmação e enviar pela integração correspondente.
5. Navegar pelo quadro durante a operação, expandir o andamento e conferir o
   resultado local e o registro na tarefa remota.
6. Se existir um envio Jira incerto, usar Conferir envio no Jira; sem referência
   exata, confirmar um candidato somente após conferir o worklog remoto.
7. Revisar uma prévia de importação e testar apenas alterações desejadas.

Envios já confirmados ou incertos não podem ser editados. Conferir não cria
worklogs. Operações interrompidas não são retomadas automaticamente.

SHA-256 do executável preparado:
`5B1BD0F3C9BD8A1DE53C2E8FEC91D9F72396009806D6AE862E38128777E6C947`.
