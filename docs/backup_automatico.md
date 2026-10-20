# Backup automático

Em **Personalizar quadro → Backup automático**, escolha a frequência (1, 6 ou
12 horas, diariamente ou semanalmente), quantidade de cópias (1 a 30) e pasta.
Use **Salvar configuração do backup**. A funcionalidade começa desativada.

Sem pasta personalizada, o desktop usa
`%LOCALAPPDATA%\Project Board\backups`. Em desenvolvimento, usa a pasta
`backups` ao lado do banco. A pasta personalizada deve ter caminho absoluto.

O aplicativo verifica a necessidade de backup a cada minuto enquanto estiver
aberto ou minimizado. Ao reabrir, uma cópia vencida é criada nessa verificação.
Não há execução enquanto o aplicativo estiver fechado.

**Criar cópia agora** usa a configuração salva, mesmo com a automação desativada.
A tela informa a pasta, o último backup concluído e o erro da última tentativa.
Os arquivos JSON podem ser restaurados pela opção **Restaurar backup**.

As cópias usam o mesmo formato do backup manual: quadro, perfil, aparência,
horas, histórico, lixeira e anexos. Credenciais e preferências internas da
integração não são incluídas nesse formato.

Uma transação de leitura mantém uma visão consistente do banco. Operações de
backup, restauração e alteração dos arquivos de anexos são serializadas no
processo. O novo arquivo é gravado temporariamente, sincronizado e renomeado
antes da retenção das cópias antigas. A retenção só remove arquivos com o padrão
exato dos backups automáticos nesta pasta; arquivos manuais são preservados.

A configuração da automação permanece local e não é substituída ao restaurar
um backup. Para proteção contra perda do computador, escolha uma pasta em outro
dispositivo ou faça também cópias externas.
