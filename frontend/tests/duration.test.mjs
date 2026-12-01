import test from 'node:test';
import assert from 'node:assert/strict';

import { durationFromParts, formatDuration, splitDuration } from '../.test-build/duration.js';
import { filterReportEntries, reportComparisons, reportCsv, reportDailyHours, reportOverdueTasks } from '../.test-build/report.js';
import { getDeadlineAlerts } from '../.test-build/deadlines.js';
import { calendarDays, shiftDays, shiftMonth, weekDays } from '../.test-build/calendar.js';

test('converte todos os minutos de 0 a 24 horas sem perder precisão', () => {
  for (let totalMinutes = 0; totalMinutes <= 24 * 60; totalMinutes += 1) {
    const value = totalMinutes / 60;
    const parts = splitDuration(value);
    assert.deepEqual(parts, {
      hours: Math.floor(totalMinutes / 60),
      minutes: totalMinutes % 60,
    });
    assert.equal(durationFromParts(parts.hours, parts.minutes, 24), value);
  }
});

test('formata durações para leitura', () => {
  assert.equal(formatDuration(0), '0min');
  assert.equal(formatDuration(0.5), '30min');
  assert.equal(formatDuration(1), '1h');
  assert.equal(formatDuration(1.25), '1h 15min');
});

test('rejeita minutos, horas e limites inválidos', () => {
  assert.throws(() => durationFromParts(0, 60, 24), /minutos entre 0 e 59/);
  assert.throws(() => durationFromParts(-1, 0, 24), /horas inteiras/);
  assert.throws(() => durationFromParts(1.5, 0, 24), /horas inteiras/);
  assert.throws(() => durationFromParts(0, 0, 24, true), /pelo menos 1 minuto/);
  assert.throws(() => durationFromParts(24, 1, 24, true), /não pode ultrapassar 24 horas/);
});

test('filtra relatórios e gera CSV compatível com Excel', () => {
  const entries=[
    {id:1,task_id:10,task_title:'Planejar',hours:1.5,note:'Texto com "aspas"',created_at:'2026-09-20T10:00:00-03:00'},
    {id:2,task_id:20,task_title:'Revisar',hours:.5,note:'',created_at:'2026-09-22T10:00:00-03:00'},
  ];
  const tasks=[{id:10,project_id:1},{id:20,project_id:2}];
  const projects=[{id:1,name:'Projeto A'},{id:2,name:'Projeto B'}];
  const filtered=filterReportEntries(entries,tasks,'2026-09-19','2026-09-21','1');
  assert.deepEqual(filtered.map(entry=>entry.id),[1]);
  const csv=reportCsv(filtered,tasks,projects);
  assert.match(csv,/Projeto A/);
  assert.match(csv,/"1,50"/);
  assert.match(csv,/"Texto com ""aspas"""/);
});

test('calcula estimado, realizado, produtividade e atrasos dos relatórios', () => {
  const entries=[{id:1,task_id:10,task_title:'Planejar',hours:1.5,note:'',created_at:'2026-09-20T10:00:00-03:00'},{id:2,task_id:10,task_title:'Planejar',hours:.5,note:'',created_at:'2026-09-20T14:00:00-03:00'}];
  const tasks=[{id:10,project_id:1,title:'Planejar',status:'todo',due_date:'2026-09-19',estimated_hours:1},{id:20,project_id:1,title:'Concluída',status:'done',due_date:'2026-09-18',estimated_hours:2}];
  const projects=[{id:1,name:'Projeto A'}];
  assert.deepEqual(reportComparisons(entries,tasks,projects,'','','1').map(item=>[item.id,item.actual,item.difference]),[[20,0,-2],[10,2,1]]);
  assert.deepEqual(reportDailyHours(entries),[{day:'2026-09-20',hours:2}]);
  assert.deepEqual(reportOverdueTasks(tasks,projects,'2026-09-25','','','1').map(item=>[item.id,item.days]),[[10,6]]);
});

test('classifica apenas prazos vencidos ou próximos', () => {
  const task=(id,title,due_date,status='todo')=>({id,title,due_date,status,project_id:1,priority:'medium',assignee:'Ana',estimated_hours:0,is_archived:false});
  const alerts=getDeadlineAlerts([
    task(1,'Atrasada','2026-09-23'),
    task(2,'Hoje','2026-09-25'),
    task(3,'Próxima','2026-09-28'),
    task(4,'Distante','2026-09-29'),
    task(5,'Concluída','2026-09-20','done'),
  ],'2026-09-25');

  assert.deepEqual(alerts.map(alert=>[alert.task.id,alert.days,alert.kind]),[
    [1,-2,'overdue'],[2,0,'today'],[3,3,'soon'],
  ]);
});

test('monta o calendário de segunda a domingo e navega entre anos', () => {
  const days = calendarDays('2026-09');
  assert.equal(days.length, 42);
  assert.deepEqual(days[0], { date: '2026-08-31', day: 31, inMonth: false });
  assert.deepEqual(days[41], { date: '2026-10-11', day: 11, inMonth: false });
  assert.equal(days.filter(day => day.inMonth).length, 30);
  assert.equal(shiftMonth('2026-12', 1), '2027-01');
  assert.equal(shiftMonth('2026-01', -1), '2025-12');
});

test('monta uma semana completa e navega entre semanas', () => {
  assert.deepEqual(weekDays('2026-09-30').map(day => day.date), [
    '2026-09-28','2026-09-29','2026-09-30','2026-10-01','2026-10-02','2026-10-03','2026-10-04',
  ]);
  assert.equal(shiftDays('2026-12-28', 7), '2027-01-04');
  assert.equal(shiftDays('2026-01-05', -7), '2025-12-29');
});


import { matchesTaskFilter, emptyTaskFilter } from '../.test-build/taskFilters.js';
test('filtros dinâmicos respeitam perfil, prazo e envio de horas',()=>{
 const task={id:1,title:'Entrega',project_id:1,status:'doing',priority:'high',assignee:' Ana ',due_date:'2026-10-01',label_ids:[2],jira:{issue_key:'ION-1'}};
 const board={projects:[{id:1,name:'Cliente'}],labels:[{id:2,name:'Urgente'}],entries:[{task_id:1,jira_state:'pending'}]};
 const match=(specialFilter,changed=task,profile='ana')=>matchesTaskFilter(changed,board,{...emptyTaskFilter,specialFilter},profile,'2026-10-07');
 assert.equal(match('mine'),true);assert.equal(match('mine',task,'Bia'),false);
 assert.equal(match('overdue'),true);assert.equal(match('overdue',{...task,status:'done'}),false);
 assert.equal(match('pending_runrun'),false); // Runrun.it was retired
 assert.equal(match('pending_jira'),true);
 const sent={...board,entries:[{task_id:1,jira_state:'sent'}]};
 assert.equal(matchesTaskFilter(task,sent,{...emptyTaskFilter,specialFilter:'pending_jira'},'ana','2026-10-07'),false);
 assert.equal(matchesTaskFilter(task,board,{...emptyTaskFilter,query:'cliente',priority:'high',labelFilter:'2'},'ana','2026-10-07'),true);
 assert.equal(matchesTaskFilter(task,board,{...emptyTaskFilter,project:'999'},'ana','2026-10-07'),false);
});

import { planningWarnings } from '../.test-build/calendarPlanning.js';
test('filtro Jira inclui pendentes e falhas e exclui enviados ou incertos',()=>{
 const task={id:1,title:'Entrega',project_id:1,status:'doing',priority:'high',assignee:'Ana',due_date:'',label_ids:[],jira:{issue_key:'ION-123'}};
 const board={projects:[],labels:[],entries:[{task_id:1,jira_state:'pending'}]};
 const match=()=>matchesTaskFilter(task,board,{...emptyTaskFilter,specialFilter:'pending_jira'},'Ana','2026-10-07');
 assert.equal(match(),true);
 board.entries[0].jira_state='failed';assert.equal(match(),true);
 board.entries[0].jira_state='uncertain';assert.equal(match(),false);
 board.entries[0].jira_state='sent';assert.equal(match(),false);
 task.jira=null;board.entries[0].jira_state='pending';assert.equal(match(),false);
});
test('avisos de calendário excluem concluídas e verificam dependências',()=>{
 const task={id:1,status:'todo',due_date:'2026-10-07',assignee:'Ana',dependency_ids:[4]};
 const tasks=[task,{...task,id:2,assignee:' ana '},{...task,id:3},{...task,id:4,due_date:'2026-10-08'}];
 assert.equal(planningWarnings(task,tasks).length,2);
 assert.equal(planningWarnings({...task,status:'done'},tasks).length,0);
 tasks[2].status='done';tasks[3].status='done';assert.equal(planningWarnings(task,tasks).length,0);
});

test('relatórios usam o dia local de trabalho quando informado',()=>{
 // Registered at 22:30 in São Paulo = 01:30 UTC of the next day.
 const entries=[{id:1,task_id:10,task_title:'Noite',hours:1,note:'',created_at:'2026-12-02T01:30:00+00:00',work_date:'2026-12-01'}];
 assert.deepEqual(reportDailyHours(entries),[{day:'2026-12-01',hours:1}]);
 assert.equal(filterReportEntries(entries,[{id:10,project_id:1}],'2026-12-01','2026-12-01','').length,1);
 assert.match(reportCsv(entries,[{id:10,project_id:1}],[{id:1,name:'P'}]),/01\/12\/2026/);
});

test('filtro de 7 dias inclui atrasadas e próximas, exclui concluídas e distantes',()=>{
 const base={id:1,title:'T',project_id:1,status:'todo',priority:'low',assignee:'Ana',label_ids:[]};
 const board={projects:[],labels:[],entries:[]};
 const week=(task)=>matchesTaskFilter(task,board,{...emptyTaskFilter,specialFilter:'week'},'Ana','2026-12-01');
 assert.equal(week({...base,due_date:'2026-11-20'}),true);
 assert.equal(week({...base,due_date:'2026-12-08'}),true);
 assert.equal(week({...base,due_date:'2026-12-09'}),false);
 assert.equal(week({...base,due_date:'2026-12-03',status:'done'}),false);
 assert.equal(week({...base,due_date:''}),false);
});
