import { beforeEach,it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import { InterfacePreferencesProvider } from '../../src/InterfacePreferences';
import { SettingsModal } from '../../src/WorkspaceModals';
import AppSidebar from '../../src/AppSidebar';
import { apiRequest } from '../../src/api';
import { APP_NAME } from '../../src/boardConfig';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
beforeEach(()=>vi.mocked(apiRequest).mockResolvedValue({}));
it('não oferece campo para mudar o nome do aplicativo',async()=>{
 render(<InterfacePreferencesProvider><SettingsModal open settings={{board_name:'Antigo',theme:'azul',appearance:'light',notifications_enabled:true}} busy={false} error="" update={{status:'idle'}} onClose={vi.fn()} onSubmit={vi.fn()} onBackup={vi.fn()} onRestore={vi.fn()} onCheckUpdate={vi.fn()} onInstallUpdate={vi.fn()}/></InterfacePreferencesProvider>);
 expect(await screen.findByRole('heading',{name:'Personalizar'})).toBeInTheDocument();
 expect(screen.queryByLabelText(/Nome do quadro/i)).not.toBeInTheDocument();
 expect(document.querySelector('input[name="board_name"]')).toBeNull();
});
it('mostra sempre o nome fixo e mantém o perfil editável',async()=>{
 render(<InterfacePreferencesProvider><AppSidebar page="Hoje" boardName={APP_NAME} profileName="Ana" taskCount={0} onPage={vi.fn()} onCustomize={vi.fn()} onProfile={vi.fn()} initials={()=> 'AN'}/></InterfacePreferencesProvider>);
 expect((await screen.findAllByText('João RunIt')).length).toBeGreaterThan(0);
 expect(screen.getByRole('button',{name:'Editar meu perfil'})).toBeInTheDocument();
});
it('mostra o resumo da nova versão em Personalizar',async()=>{
 render(<InterfacePreferencesProvider><SettingsModal open settings={{board_name:'',theme:'azul',appearance:'light',notifications_enabled:true}} busy={false} error="" update={{status:'ok',current_version:'1.13.0',latest_version:'1.14.0',available:true,download_ready:true,notes:'### Adicionado\n- **Novidades** ao atualizar.'}} onClose={vi.fn()} onSubmit={vi.fn()} onBackup={vi.fn()} onRestore={vi.fn()} onCheckUpdate={vi.fn()} onInstallUpdate={vi.fn()}/></InterfacePreferencesProvider>);
 expect(await screen.findByText('O que há de novo na versão 1.14.0')).toBeInTheDocument();
 expect(screen.getByText('Novidades',{selector:'strong'})).toBeInTheDocument();
});
