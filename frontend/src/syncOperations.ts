export type SyncOperation={provider:'jira'|'runrun';operation:string;data:Record<string,unknown>};
// Preserve callers' endpoint contracts while moving long operations to the queue.
export function syncOperation(path:string,method:string,body?:unknown):SyncOperation|null {
 const data=(body||{}) as Record<string,unknown>,url=new URL(path,'http://local');
 if(path.startsWith('/integrations/jira/')){
  let match=url.pathname.match(/\/projects\/([^/]+)\/(preview|import)$/);
  if(match&&(method==='POST'||method==='GET'&&match[2]==='preview'))return {provider:'jira',operation:match[2],data:{...data,project_key:match[1],...(method==='GET'?{include_completed:url.searchParams.get('include_completed')==='true',incremental:url.searchParams.get('incremental')!=='false'}:{})}};
  match=url.pathname.match(/\/entries\/(\d+)\/(send|check)$/);
  if(match&&method==='POST')return {provider:'jira',operation:match[2]==='send'?'hours':'check',data:{entry_id:Number(match[1])}};
  match=url.pathname.match(/\/tasks\/(\d+)\/(hours|status)$/);
  if(match&&method==='POST')return {provider:'jira',operation:match[2],data:{task_id:Number(match[1])}};
  if(method==='POST'&&path.endsWith('/hours/send'))return {provider:'jira',operation:'hours',data};
  if(method==='POST'&&path.endsWith('/statuses/send'))return {provider:'jira',operation:'status',data};
 }
 if(path.startsWith('/integrations/runrunit/')&&method==='POST'){
  if(path.endsWith('/preview')||path.endsWith('/import'))return {provider:'runrun',operation:path.endsWith('/preview')?'preview':'import',data};
  const match=path.match(/\/tasks\/(\d+)\/sync-hours$/);
  if(match)return {provider:'runrun',operation:'hours',data:{task_id:Number(match[1])}};
  if(path.endsWith('/sync-hours')||path.endsWith('/retry-hours'))return {provider:'runrun',operation:'hours',data:{...data,retry_only:path.endsWith('/retry-hours')}};
  if(path.endsWith('/sync-statuses'))return {provider:'runrun',operation:'status',data};
 }
 return null;
}
