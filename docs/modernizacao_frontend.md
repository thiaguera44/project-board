# Modernização da interface

Atualizada em 7 de outubro de 2026.

## Etapas anteriores concluídas

- Edição de tarefas em painel lateral com cabeçalho e ações fixas.
- Janelas para dependências, etiquetas, checklist, anexos, anotações, integrações e histórico.
- Listas progressivas: 5 tarefas por coluna do Kanban e 8 na tabela, com Mais tarefas e Mostrar menos.

## Nova lista — oito tópicos concluídos

1. Navegação agrupada e recolhível, com favoritos salvos.
2. Cartões compactos ou detalhados e seleção das informações visíveis. Ações de horas e cronômetros permanecem acessíveis.
3. Filtros em janela própria, filtros salvos e indicadores removíveis dos filtros ativos.
4. Dashboard: ocultar painéis e reordenar indicadores entre si e gráficos entre si.
5. Revisão de espaçamento, fontes, bordas e hierarquia visual.
6. Densidade compacta ou confortável.
7. Confirmações discretas e andamento das sincronizações no cabeçalho.
8. Adaptação do cabeçalho e painéis para janelas menores, nos modos claro e escuro.

## Como personalizar

Clique em Personalizar quadro ou Personalizar Dashboard e expanda Visualização e organização.
Estas escolhas são salvas automaticamente no espaço de trabalho, mesmo ao fechar a janela.
Nome, cores e aparência continuam sendo aplicados pelo botão Aplicar personalização.
Restaurar visualização padrão redefine densidade, cartões e painéis do Dashboard.

Os detalhes das tarefas abrem em diálogos dentro do aplicativo. Fechá-los preserva
os campos no formulário principal. Etiquetas e dependências são gravadas ao salvar
a tarefa; operações imediatas, como adicionar anexos, mantêm esse funcionamento.

## Validação

- 102 testes backend, 11 testes de regras frontend e 23 cenários da interface aprovados.
- Compilação de tipos e da interface aprovada.
- Prévia com dados fictícios em banco separado: Dashboard, preferências persistentes,
  filtros, confirmações, sincronizações, modo escuro e larguras de 700 e 390 pixels.
- Revisão das superfícies das janelas para evitar transparência indevida.

### Padronização dos controles

Caixas de seleção com tamanho fixo, junto aos textos; setas do Dashboard em
colunas fixas. A opção de envio automático de horas usa o mesmo alinhamento.
Correção de especificidade em relação aos estilos de campos comuns.
