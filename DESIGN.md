# Project Board — centro de comando de trabalho

Direção confirmada: uma ferramenta profissional, calma e precisa, inspirada na legibilidade de bons ambientes de trabalho digitais. O conteúdo lidera; a interface organiza, orienta e desaparece durante o uso.

## Sistema visual

- Modo: Operate. Cada tela prioriza a ação mais frequente e revela detalhes progressivamente.
- Tipografia: Segoe UI Variable e Segoe UI; corpo de 13–14px, títulos de página de 27–36px e números tabulares.
- Superfícies: fundo frio suavemente tingido, conteúdo sólido, linhas discretas e elevação apenas para janelas flutuantes.
- Ritmo: alvos de interação com pelo menos 40px; intervalos de 4, 8, 12, 16, 20, 28, 36 e 48px; raios concêntricos de 9, 12 e 16px.
- Navegação: lateral compacta, grupos recolhíveis e seleção inequívoca pela paleta escolhida.
- Assinatura: o Kanban funciona como uma faixa operacional contínua; títulos, contagens e ações mantêm alinhamento estável.
- Janelas: edição de tarefas acontece em painel lateral com seções progressivas; diálogos centrais ficam reservados a ações curtas e focadas.
- Responsividade: cabeçalho reorganiza controles, tabelas e Kanban preservam rolagem própria e o painel lateral ocupa a tela em larguras pequenas.
- Estados: foco visível, hover discreto, pressão em escala 0,97, mensagens recuperáveis, contraste claro/escuro e movimento reduzido respeitado.
- Personalização: todas as paletas existentes continuam válidas e alimentam o mesmo sistema de tokens.
- Profundidade espacial: uma luz ambiente discreta acompanha o ponteiro em dispositivos adequados; cabeçalho e navegação usam translucidez funcional, enquanto dados e formulários permanecem sólidos. O efeito desaparece em telas pequenas ou com movimento reduzido.
- Movimento operacional: trocas de área usam View Transitions com fallback estático; diálogos se transformam a partir de uma escala curta e o editor lateral entra como continuidade espacial da tarefa.
- Dados vivos: gráficos revelam seus valores com interpolação suave, barras e progresso respondem a atualizações sem saltos e numerais operacionais usam alinhamento tabular.
- Física do Kanban: cartões pousam com uma mola curta, elevam durante o arraste e mantêm movimento reduzido como alternativa sem animação.
- Escala: colunas extensas carregam tarefas progressivamente perto da área visível; listas secundárias usam contenção de renderização para preservar a resposta da interface.

## Visual Tech (1.9, padrão)

Camada `frontend/src/tech.css`, ativa com `.app[data-style="tech"]`; o visual Clássico segue intacto.

- Ideia: painel de controle discreto. A estrutura e os textos não mudam; a luz só aparece onde algo está vivo (cronômetro rodando, item ativo, foco).
- Fundo: grade de pontos de 22px com luz ambiente estática nos cantos, esmaecendo para baixo. Sem efeitos que sigam o ponteiro.
- Tipografia: Segoe UI Variable no texto; Cascadia Mono (alternativa Consolas) em tempo, contagens, datas, cabeçalhos de tabela e rótulos curtos em maiúsculas.
- Cor: tokens `--theme-*` por paleta e modo, mais `--accent-glow` (brilho decorativo) e `--live-text` (texto de estado ativo com contraste ≥ 4,5:1). Status: a fazer = ardósia, fazendo = brilho da paleta, em aguardo = âmbar, concluído = verde.
- Superfícies: borda de 1px, linha de luz no topo dos painéis, cabeçalho e menu translúcidos com desfoque; conteúdo e formulários sólidos.
- Movimento: pulso do cronômetro, piscar do selo "AO VIVO" e entrada do título; tudo desligado com movimento reduzido. Alto contraste remove os decorativos.

## Restrições

Preservar funcionalidades, textos factuais, dados, paletas e preferências de densidade. O projeto usa CSS próprio; aplicar os princípios de composição, variantes e tokens sem uma migração estrutural para Tailwind/shadcn neste trabalho.
