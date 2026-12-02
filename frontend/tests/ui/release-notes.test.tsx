import { it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ReleaseNotesDialog,{ ReleaseNotesBody } from '../../src/ReleaseNotesDialog';
import { changelogBetween,compareVersions,parseNotes } from '../../src/releaseNotes';
import changelog from '../../../CHANGELOG.md?raw';

const release=`## João RunIt 1.12.0

### Exclusão de projetos em massa
- Na tela **Projetos**, clique em **Selecionar projetos**.
- Uma confirmação mostra o total.

### Como instalar ou atualizar
- Baixe **JoaoRunIt-Setup.exe** abaixo.

Detalhes no [CHANGELOG](https://github.com/x/y/blob/main/CHANGELOG.md).`;

it('compara versões numericamente',()=>{
 expect(compareVersions('1.10.0','1.9.1')).toBe(1);expect(compareVersions('v1.13.0','1.13.0')).toBe(0);expect(compareVersions('1.2.9','1.12.0')).toBe(-1);
});

it('resume a release sem a parte de instalação nem links',()=>{
 expect(parseNotes(release)).toEqual([{kind:'heading',text:'Exclusão de projetos em massa'},{kind:'item',text:'Na tela **Projetos**, clique em **Selecionar projetos**.'},{kind:'item',text:'Uma confirmação mostra o total.'}]);
 render(<ReleaseNotesBody markdown={release}/>);
 expect(screen.getByText('Projetos').tagName).toBe('STRONG');expect(screen.queryByText(/Baixe/)).not.toBeInTheDocument();expect(screen.queryByText(/CHANGELOG/)).not.toBeInTheDocument();
});

it('pega no CHANGELOG só as versões novas para o usuário',()=>{
 const text=changelogBetween(changelog,'1.12.0','1.13.0');
 expect(text).toContain('## [1.13.0]');expect(text).toContain('## [1.12.1]');expect(text).not.toContain('## [1.12.0]');
 const blocks=parseNotes(text);
 expect(blocks[0]).toEqual({kind:'version',text:'Versão 1.13.0 · status nos dois sentidos'});
 expect(blocks.some(block=>block.kind==='heading'&&block.text==='Novidades')).toBe(true);
 expect(changelogBetween(changelog,'1.13.0','1.13.0')).toBe('');
});

it('avisa da nova versão com o resumo e permite instalar ou adiar',async()=>{
 const onInstall=vi.fn(),onClose=vi.fn(),user=userEvent.setup();
 render(<ReleaseNotesDialog mode="available" version="1.14.0" markdown={release} canInstall onInstall={onInstall} onClose={onClose}/>);
 expect(screen.getByRole('heading',{name:/Nova versão 1.14.0 disponível/})).toBeInTheDocument();
 expect(screen.getByText(/Uma confirmação mostra o total/)).toBeInTheDocument();
 await user.click(screen.getByRole('button',{name:/Baixar e instalar/}));expect(onInstall).toHaveBeenCalled();
 await user.click(screen.getByRole('button',{name:'Depois'}));expect(onClose).toHaveBeenCalled();
});

it('mostra as novidades depois de atualizar',async()=>{
 const onClose=vi.fn(),user=userEvent.setup();
 render(<ReleaseNotesDialog mode="installed" version="1.13.0" markdown={changelogBetween(changelog,'1.12.1','1.13.0')} onClose={onClose}/>);
 expect(screen.getByRole('heading',{name:/Novidades da versão 1.13.0/})).toBeInTheDocument();
 expect(screen.getByText(/Status de projetos ↔ épicos/)).toBeInTheDocument();
 expect(screen.queryByRole('button',{name:/Baixar e instalar/})).not.toBeInTheDocument();
 await user.click(screen.getByRole('button',{name:'Entendi'}));expect(onClose).toHaveBeenCalled();
});
