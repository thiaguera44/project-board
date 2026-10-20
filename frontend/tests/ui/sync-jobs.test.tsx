import { describe,it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import SyncActivity from '../../src/SyncActivity';
function response(body:unknown){return {ok:true,json:async()=>body} as Response}
describe('Operações em segundo plano',()=>{
 it('transforma o envio em uma única operação e acompanha sem repetir o POST',async()=>{
  const fetcher=vi.fn().mockResolvedValueOnce(response({id:'job-1',state:'queued'})).mockResolvedValueOnce(response({id:'job-1',state:'success',result:{sent:1}}));vi.stubGlobal('fetch',fetcher);
  const result=await apiRequest('/integrations/jira/entries/7/send','POST');
  expect(result.sent).toBe(1);expect(fetcher).toHaveBeenCalledTimes(2);
  expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({provider:'jira',operation:'hours',data:{entry_id:7}});
  expect(fetcher.mock.calls[1][0]).toBe('/api/sync/jobs/job-1');
 });
 it('expande o andamento e os resultados individuais sem bloquear a navegação',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue(response([{id:'1',provider:'jira',operation:'hours',state:'running',done:1,total:2,message:'Enviando horas',created_at:'2026-10-07T12:00:00Z',items:[{entry_id:7,issue_key:'ION-1',state:'sent'}]}])));
  const open=vi.fn(),user=userEvent.setup();render(<SyncActivity onOpen={open} onChanged={vi.fn()}/>);
  await user.click(await screen.findByText('1 operação(ões) em andamento'));
  expect(screen.getByRole('progressbar')).toHaveAttribute('value','1');
  await user.click(screen.getByText(/Resultados por tarefa/));expect(screen.getByText('ION-1 · Enviado')).toBeInTheDocument();
  await user.click(screen.getByRole('button',{name:'Abrir central de sincronização'}));expect(open).toHaveBeenCalledOnce();
 });
});
