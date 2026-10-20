# Testes da interface

A suíte usa Vitest, React Testing Library e user-event, com DOM simulado por jsdom.
Execute `npm test` em frontend ou `./test-project.ps1` na raiz para incluir backend,
verificação de tipos, regras de negócio e fluxos da interface.

Cobertura inicial: salvar/cancelar tarefa, proteção de rascunho, data de horas,
cronômetros paralelos, pausa/retomada/finalização, busca, paginação, foco por Tab,
busca Jira/Runrun.it e bloqueio visual de reenvios incertos.

Dados e respostas das integrações são simulados. Os testes não acessam contas,
credenciais nem dados pessoais. jsdom não valida desenho, motor nativo de diálogo
ou WebView2; a conferência visual e o teste no executável continuam necessários.

Documentação: https://vitest.dev/guide/environment.html e
https://testing-library.com/docs/react-testing-library/intro/.
