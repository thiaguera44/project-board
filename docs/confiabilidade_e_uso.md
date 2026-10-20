# Confiabilidade e facilidade de uso

Ordem autorizada pelo usuário em 7 de outubro de 2026, com aviso a cada conclusão.

1. Testes automatizados da interface — concluído: 12 cenários iniciais; integrados a npm test e test-project.ps1.
2. Conferência de envios Jira incertos — concluído: referência única, confirmação automática ou revisão manual de registros antigos.
3. Central de sincronização Jira e Runrun.it — concluído: filtros, histórico local e acesso às pendências.
4. Operações em segundo plano com progresso — concluído: fila serial, histórico limitado, resultados individuais e proteção contra repetição após interrupção.
5. Revisão diária das horas — concluído: data, totais por projeto, edição protegida, seleção por destino e tarefas em andamento sem horas.
6. Versão consolidada e publicação — versão 1.2.0 preparada; publicação após teste dos novos fluxos na conta real.

A publicação depende da validação funcional no executável e nas integrações reais.

## Operações e revisão

A central reúne horas e status das duas integrações. Os registros Jira preservados
mesmo após excluir a hora local continuam disponíveis para conferência.
Importações, prévias, envio de horas, conferências e mudanças de status executam
em uma fila única. O painel recolhível mostra as últimas 30 operações; o histórico
retém até 100 concluídas. As operações em andamento não são removidas.
Resultados de importação mostram dados preparados; só a conclusão confirma o commit.
Ao reabrir o aplicativo, operações interrompidas exigem revisão e não são reenviadas.
A fila não é retomada automaticamente. Restaurar backup exige aguardar a fila.
Envios de horas conservam a seleção e conferem mudanças nos registros, vínculos e
conexão antes de começar. Registros acrescentados depois não entram naquele envio.

A revisão diária usa a data registrada na hora local, como a tela de horas.
Tarefas sem horas são as que estão em andamento agora, não o status histórico.
Os destinos são independentes: enviar ao Jira não envia ao Runrun.it.
Não há promessa de contabilização exclusiva entre integrações.

Validação: 101 testes backend, 11 testes frontend de regras e 16 cenários UI.
Os cenários UI usam DOM simulado; o executável e as permissões reais requerem teste.
