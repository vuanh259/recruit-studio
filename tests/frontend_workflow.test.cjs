// Contract tests for the frontend controller using an in-memory DOM and HTTP
// doubles. No browser automation and no live database writes.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {webcrypto} = require('node:crypto');

const jobId = '10000000-0000-4000-8000-000000000001';
const appId = '10000000-0000-4000-8000-000000000002';
const candidateId = '10000000-0000-4000-8000-000000000003';
const resumeId = '10000000-0000-4000-8000-000000000004';

function harness({multiple = false, drafts, href, storage, extraJobs = [], account = false, accountId = candidateId, initialRole = 'RECRUITER', managerJobs = false} = {}) {
  const elements = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, {id, value:'', textContent:'', innerHTML:'', style:{},
      classList:{add(){},remove(){},toggle(){}}, handlers:{}, addEventListener(type,fn){this.handlers[type]=fn;}, append(){}});
    return elements.get(id);
  };
  const listeners = {};
  const requests = [];
  const notices = [];
  let uploaded = false, scored = false, failScreening = false, processingFailed = false;
  const uploads = [];
  let role = initialRole;
  const me = () => ({id:accountId,email:"hr@test.invalid",full_name:"Test HR",role});
  let currentJobs = [{id:jobId,title:'Backend',body:'Python SQL',status:'OPEN'}, ...extraJobs];
  const localMap = storage || new Map();
  const localStorageMock = {
    getItem: k => localMap.get(k) ?? null,
    setItem: (k, v) => localMap.set(k, String(v)),
    removeItem: k => localMap.delete(k),
    clear: () => localMap.clear(),
  };
  const ctx = {
    console, Headers, FormData, File, Blob, crypto:webcrypto, setTimeout, clearTimeout, confirm: () => true, prompt: () => 'Test forward note',
    sessionStorage:{getItem:k=>k==='recruit-studio-hr-token'?'test-token':localStorageMock.getItem(k),setItem:localStorageMock.setItem,removeItem:localStorageMock.removeItem},
    localStorage: localStorageMock,
    document:{head:{append(){}},body:{append(){},classList:{add(){},remove(){}}}},
    state:{jobs:[],files:[],sampleIds:[],poolIds:[],records:{},interviewResults:{},weights:[40,30,15,15]},
    candidates:[],talentPool:[],editingJdId:null,jdCriteriaEditing:false,selectedId:null,interviewCandidateId:null,
    $:element, job:()=>ctx.state.jobs.find(j=>j.id===ctx.state.currentJdId),
    jobIsValid:()=>Boolean(ctx.job().title && ctx.job().body),
    weightsValid:()=>ctx.state.weights.reduce((a,b)=>a+b,0)===100,
    activeCandidates:()=>ctx.candidates.filter(c=>ctx.state.sampleIds.includes(c.id)),
    candidate:id=>ctx.candidates.find(c=>c.id===id),
    signature:()=>ctx.state.currentJdId,
    escapeHtml:s=>String(s),icon:()=>'',toast:s=>notices.push(s),
    poolEntries:()=>[],attachPoolEntry(){},sendPoolJd(){},sendPoolJdAll(){},renderPool(){},
    openCv:id=>{ctx.openedCv={id,jobId:ctx.state.currentJdId};},
    goStep:n=>ctx.state.step=n,
    activateJd:id=>{ctx.state.currentJdId=id;},
    getInterviewResult:()=>({levelScores:{},levelQuestionTexts:{}}),
    googleDriveFileId: (value) => { try { const url = new URL(value); const m = url.pathname.match(/\/d\/([a-zA-Z0-9_-]+)/); return m ? m[1] : (url.searchParams.get('id') || null); } catch { return null; } },
    fetch:async (url, options={}) => {
      requests.push({url,options});
      let data = {};
      let status = 200;
      if (url==='/health') data={status:'ok',ai_mode:'demo'};
      else if (url==='/api/v1/auth/me' && account) data=me();
      else if (url==='/api/v1/auth/role' && account) {role=JSON.parse(options.body).role;data=me();}
      else if (url==='/api/v1/talent-pool') data=[];
      else if (url.startsWith('/api/v1/jobs/') && options.method === 'DELETE') { const delId = url.split('/').pop(); currentJobs = currentJobs.filter(j => j.id !== delId); data = {}; }
      else if (url==='/api/v1/jobs' && options.method==='POST') { const b = JSON.parse(options.body); data={id:'new-job-id',...b,updated_at:new Date().toISOString()}; }
      else if (url==='/api/v1/jobs' && !options.method) data = account && role==='HIRING_MANAGER' && !managerJobs ? [] : currentJobs;
      else if (url===`/api/v1/jobs/${jobId}`) data={id:jobId};
      else if (url.endsWith('/criteria') && !options.method) data={confirmed:true,criteria:{required_skills:['Python'],preferred_skills:[],experience_requirements:[],education_requirements:[]}};
      else if (url.endsWith('/candidates')) data=uploaded?(multiple?uploads:[{application_id:appId,resume_id:resumeId}]).map(row=>({...row,candidate_id:candidateId,candidate_name:'Demo',candidate_email:'test@example.test',job_title:'Backend',fit_score:scored?0:null,recruiter_status:'PENDING'})):[];
      else if (url==='/api/v1/resumes/upload' || url==='/api/v1/resumes/import-drive') {
        uploaded=true;data=multiple?{application_id:webcrypto.randomUUID(),resume_id:webcrypto.randomUUID()}:{application_id:appId,resume_id:resumeId};
        uploads.push(data);
      }
      else if (url.endsWith('/process')) data=processingFailed?{status:'FAILED',error:'Unreadable CV'}:{status:'READY'};
      else if (url.endsWith('/screening') && options.method==='POST') {
        if (failScreening) {status=503;data={detail:'Temporary failure'};failScreening=false;}
        else {scored=true;data={status:'COMPLETED',fit_score:0};}
      } else if (url.endsWith('/screening')) data={fit_score:0,adjusted_score:0,criteria:[],cv_text:multiple?url:'Python',gaps:[]};
      else if (url.endsWith('/interviews')) data=[];
      else if (url.includes('/forward')) data={success:true,manager_notes:'Forwarded'};
      else if (url.includes('/score') && options.method==='PUT') data={success:true};
      return {ok:status<400,status,headers:new Headers({'content-type':'application/json'}),json:async()=>data};
    },
  };
  ctx.document.createElement=()=>element(Symbol());
  ctx.document.getElementById=element;
  ctx.document.querySelector=()=>null;
  ctx.document.querySelectorAll=()=>[];
  ctx.document.addEventListener=(type,fn)=>(listeners[type]??=[]).push(fn);
  for(const name of ['buildInterviewQuestionSets','openInterview','setInterviewQuestionScore','regenerateInterviewQuestion',
    'regenerateInterviewSet','decide','reviewCriterion','renderUploads','renderJdAnalysis','renderStep','renderJdLibrary',
    'renderCandidateHub','renderCandidates','renderApproved','renderRecruitmentResults','updateSummary',
    'markBusy','markSaved','setSystemState','save','syncJobFields','closeJdEditor']) ctx[name]=()=>{};
  ctx.navigate = page => { ctx.state.page = page; };
  ctx.scoreInfo=()=>({});
  ctx.record=c=>ctx.state.records[ctx.signature()]?.[c.id] || {reviews:{}};
  ctx.window=ctx;
  if (href) {
    ctx.URL=URL;
    ctx.location={href};
    ctx.history={pushState:(_state,_title,url)=>{ctx.location.href=String(url);}};
    ctx.addEventListener=(type,fn)=>(listeners[type]??=[]).push(fn);
    ctx.navigate=page=>{ctx.state.page=page;};
  }
  if (drafts) ctx.indexedDB={open:name=>{
    if (!drafts.has(name)) drafts.set(name,new Map());
    const accountDrafts=drafts.get(name);
    const request={};
    setImmediate(()=>{
      request.result={close(){},transaction:()=>{
        const tx={objectStore:()=>({
          getAll:()=>({result:[...accountDrafts.values()]}),
          put:row=>{accountDrafts.set(row.key,row);return {};},
          delete:key=>{accountDrafts.delete(key);return {};},
        })};
        setImmediate(()=>tx.oncomplete());return tx;
      }};
      request.onsuccess();
    });
    return request;
  }};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync('frontend/api.js','utf8'),ctx);
  return {ctx,requests,notices,listeners, localMap, failNextScreening:()=>failScreening=true, failProcessing:()=>processingFailed=true};
}

const settle = async()=>{for(let i=0;i<8;i++) await new Promise(resolve=>setImmediate(resolve));};

test('draft-like flow queues CV, uploads once, persists screening, then opens step 4',async()=>{
  const h=harness(); await settle();
  assert.equal(h.ctx.job().criteriaConfirmed,true);
  h.ctx.goStep(3);await settle();assert.equal(h.ctx.state.step,3);
  h.ctx.receiveFiles([new File(['%PDF-test'],'test.pdf',{type:'application/pdf'})]);
  assert.equal(h.ctx.state.files.length,1);
  assert.equal(h.requests.filter(r=>r.url.endsWith('/resumes/upload')).length,0);
  h.ctx.goStep(4);await settle();
  assert.equal(h.ctx.state.step,4);
  assert.equal(h.ctx.state.files.length,0);
  assert.equal(h.ctx.candidates[0].score,0);
  assert.equal(h.requests.filter(r=>r.url.endsWith('/resumes/upload')).length,1);
});

test('retry after screening error reuses uploaded resume instead of uploading again',async()=>{
  const h=harness();await settle();h.failNextScreening();
  h.ctx.receiveFiles([new File(['pdf'],'test.pdf')]);h.ctx.goStep(4);await settle();
  assert.equal(h.ctx.state.files.length,1);assert.match(h.ctx.state.files[0].error,/Temporary/);
  h.ctx.goStep(4);await settle();
  assert.equal(h.ctx.state.files.length,0);
  assert.equal(h.requests.filter(r=>r.url.endsWith('/resumes/upload')).length,1);
});

test('invalid weights block next step without sending a weight update',async()=>{
  const h=harness();await settle();h.ctx.state.weights=[100,30,15,15];
  h.ctx.goStep(3);await settle();
  assert.notEqual(h.ctx.state.step,3);
  assert.equal(h.requests.filter(r=>r.url.endsWith('/weights')).length,0);
});

test('FAILED processing response never proceeds to screening',async()=>{
  const h=harness();await settle();h.failProcessing();
  h.ctx.receiveFiles([new File(['pdf'],'test.pdf')]);h.ctx.goStep(4);await settle();
  assert.equal(h.requests.filter(r=>r.url.endsWith('/screening')&&r.options.method==='POST').length,0);
  assert.match(h.ctx.state.files[0].error,/Unreadable/);
});

test('confirmation persists editable criteria and advances only after success',async()=>{
  const h=harness();await settle();
  h.ctx.job().criteriaDraft.required_skills=['Docker'];h.ctx.job().criteriaConfirmed=false;
  const button={dataset:{action:'confirm-jd'}};
  h.listeners.click[0]({target:{closest:()=>button},preventDefault(){},stopImmediatePropagation(){}});
  await settle();
  const request=h.requests.find(r=>r.url.endsWith('/criteria')&&r.options.method==='POST');
  assert.deepEqual(JSON.parse(request.options.body).required_skills,['Docker']);
  assert.equal(h.ctx.state.step,2);
});

test('three CV versions for one candidate remain three rows with their own evidence', async () => {
  const h = harness({multiple:true}); await settle();
  h.ctx.receiveFiles(['one','two','three'].map(name => new File([name], name+'.pdf')));
  assert.equal(h.ctx.state.files.length, 3);
  assert.equal(h.requests.filter(r=>r.url.endsWith('/resumes/upload')).length, 0);
  h.ctx.goStep(4); await settle();
  const rows = h.ctx.activeCandidates();
  assert.equal(rows.length, 3);
  assert.equal(new Set(rows.map(c=>c.id)).size, 3);
  for (const row of rows) {
    assert.equal(row.candidateId, candidateId);
    assert.equal(row.id, row.applicationId);
    assert.match(row.cv, new RegExp(row.applicationId));
  }
  assert.equal(h.requests.filter(r=>r.url.endsWith('/screening')&&r.options.method==='POST').length, 3);
});

test('queued CV files survive reload without server uploads', async () => {
  const drafts=new Map();
  const first=harness({drafts,account:true}); await settle();
  first.ctx.receiveFiles(['one','two','three'].map(name=>new File([name], name+'.pdf')));
  await settle();
  const reloaded=harness({drafts,account:true}); await settle();
  assert.equal(reloaded.ctx.state.files.length,3);
  assert.equal(reloaded.requests.filter(r=>r.url.endsWith('/resumes/upload')).length,0);
  const other=harness({drafts,account:true,accountId:'another-account'}); await settle();
  assert.equal(other.ctx.state.files.length,0);
  const returned=harness({drafts,account:true}); await settle();
  assert.equal(returned.ctx.state.files.length,3);
});

test('direct workflow URL restores JD and step; navigation changes the URL', async () => {
  const h=harness({href:`http://localhost/workflow?jd=${jobId}&step=3`}); await settle();
  assert.equal(h.ctx.state.currentJdId,jobId);
  assert.equal(h.ctx.state.page,'workflow');
  assert.equal(h.ctx.state.step,3);
  h.ctx.navigate('jds');
  assert.equal(new URL(h.ctx.location.href).pathname,'/jds');
  h.ctx.location.href=`http://localhost/workflow?jd=${jobId}&step=2`;
  h.listeners.popstate[0]();
  assert.equal(h.ctx.state.page,'workflow');
  assert.equal(h.ctx.state.step,2);
});

test('cached snapshot renders jobs and candidates synchronously before network requests', async () => {
  const snapshotJobId = '20000000-0000-4000-8000-000000000001';
  const snapshotAppId = '20000000-0000-4000-8000-000000000002';
  const storage = new Map([
    ['recruit-studio-live-snapshot-v2', JSON.stringify({
      version: 1, timestamp: Date.now(),
      currentJdId: snapshotJobId,
      step: 4,
      page: 'workflow',
      jobs: [{ id: snapshotJobId, title: 'Snapshot Job', team: 'Tech', body: 'Python', status: 'active', sampleIds: [snapshotAppId], poolIds: [], uploads: [], weights: [40, 30, 15, 15] }],
      candidates: [{ id: snapshotAppId, candidateId: 'c-1', applicationId: snapshotAppId, name: 'Cached Candidate', email: 'cached@example.test', status: 'approved', score: 92, cv: 'Cached CV', criteria: [], skills: [] }],
      talentPool: [],
      records: {},
      interviewResults: {},
      candidateCache: [[snapshotJobId, [{ id: snapshotAppId, candidateId: 'c-1', applicationId: snapshotAppId, name: 'Cached Candidate', email: 'cached@example.test', status: 'approved', score: 92, cv: 'Cached CV', criteria: [], skills: [] }]]],
    })]
  ]);
  const h = harness({storage});
  assert.equal(h.ctx.state.currentJdId, snapshotJobId);
  assert.equal(h.ctx.state.jobs[0].title, 'Snapshot Job');
  assert.equal(h.ctx.candidates[0].name, 'Cached Candidate');
  assert.equal(h.ctx.activeCandidates().length, 1);
  assert.equal(h.ctx.activeCandidates()[0].score, 92);
});

test('other JD details are fetched on demand', async () => {
  const job2Id = '30000000-0000-4000-8000-000000000001';
  const h = harness({extraJobs: [{id: job2Id, title: 'Frontend Engineer', body: 'React CSS', status: 'OPEN'}]});
  await settle();
  assert.ok(!h.requests.some(r => r.url === `/api/v1/jobs/${job2Id}/candidates`));
  h.ctx.activateJd(job2Id);
  assert.equal(h.ctx.state.currentJdId, job2Id);
});

test('viewJdCandidates directly switches to step 4 without intermediate step 1', async () => {
  const h = harness(); await settle();
  h.ctx.navigate('jds');
  assert.equal(h.ctx.state.page, 'jds');
  h.ctx.viewJdCandidates(jobId);
  assert.equal(h.ctx.state.page, 'workflow');
  assert.equal(h.ctx.state.step, 4);
});

test('deleting a JD keeps user on current page and does not redirect to pool', async () => {
  const job2Id = '40000000-0000-4000-8000-000000000001';
  const h = harness({
    href: 'http://localhost/pool',
    extraJobs: [{id: job2Id, title: 'Job to Delete', body: 'Go SQL', status: 'OPEN'}]
  });
  await settle();
  h.ctx.navigate('jds');
  assert.equal(h.ctx.state.page, 'jds');

  // Trigger click on delete button
  const clickListeners = h.listeners.click || [];
  const fakeEvent = {
    target: { closest: selector => selector === 'button' ? { dataset: { deleteJd: job2Id } } : null },
    preventDefault() {},
    stopImmediatePropagation() {}
  };
  for (const fn of clickListeners) fn(fakeEvent);
  await settle();
  // Must stay on 'jds' page and not jump to 'pool'
  assert.equal(h.ctx.state.page, 'jds');
  assert.ok(!h.ctx.state.jobs.some(j => j.id === job2Id));
});


test('backend adjusted score is not penalized twice',async()=>{
  const h=harness();await settle();
  h.ctx.state.records[h.ctx.signature()]={probe:{reviews:{skill:'rejected'}}};
  assert.equal(h.ctx.scoreInfo({id:'probe',server:true,score:94,baseScore:100}).value,94);
});

test('fresh screening detail replaces cached scores',async()=>{
  const h=harness();await settle();h.ctx.receiveFiles([new File(['pdf'],'one.pdf')]);
  h.ctx.goStep(4);await settle();const original=h.ctx.fetch;
  h.ctx.fetch=async(url,options)=>{
    const response=await original(url,options);
    if(url.endsWith('/screening')&&!options?.method) {
      const data=await response.json();return {...response,json:async()=>({...data,adjusted_score:90})};
    }
    return response;
  };
  h.ctx.activateJd(jobId);await settle();assert.equal(h.ctx.candidates[0].score,90);
});

test('switching JD during screening is blocked and preserves the selected batch',async()=>{
  const b='50000000-0000-4000-8000-000000000001';
  const h=harness({extraJobs:[{id:b,title:'B',body:'React',status:'OPEN'}]});await settle();
  h.ctx.activateJd(b);await settle();h.ctx.receiveFiles([new File(['B'],'B.pdf')]);
  h.ctx.activateJd(jobId);await settle();h.ctx.receiveFiles([new File(['A'],'A.pdf')]);
  let release;const original=h.ctx.fetch;
  h.ctx.fetch=async(url,options)=>{if(url.endsWith('/weights'))await new Promise(r=>release=r);return original(url,options);};
  h.ctx.goStep(4);h.ctx.viewJdCandidates(b);release();await settle();
  const upload=h.requests.find(r=>r.url.endsWith('/resumes/upload'));
  assert.equal(upload.options.body.get('job_id'),jobId);
  assert.equal(upload.options.body.get('file').name,'A.pdf');
});

test('deleting the last JD always leaves a valid empty job for render',async()=>{
  const h=harness();await settle();
  h.ctx.renderJdLibrary=()=>assert.ok(h.ctx.job());
  h.listeners.click[0]({target:{closest:()=>({dataset:{deleteJd:jobId}})},preventDefault(){},stopImmediatePropagation(){}});
  await settle();assert.equal(h.ctx.job().id,'local-draft');
});


test('screening retry preserves idempotency key after a failed response',async()=>{
  const h=harness();await settle();h.failNextScreening();
  h.ctx.receiveFiles([new File(['pdf'],'retry.pdf')]);h.ctx.goStep(4);await settle();
  h.ctx.goStep(4);await settle();
  const calls=h.requests.filter(r=>r.url.endsWith('/screening')&&r.options.method==='POST');
  assert.equal(calls.length,2);
  assert.equal(calls[0].options.headers.get('Idempotency-Key'),calls[1].options.headers.get('Idempotency-Key'));
});

test('submitting a Google Drive CV link queues it and imports via backend on screening', async () => {
  const h = harness(); await settle();
  assert.equal(h.ctx.job().criteriaConfirmed, true);
  h.ctx.receiveGoogleDriveLink('https://drive.google.com/file/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs/view');
  assert.equal(h.ctx.state.files.length, 1);
  assert.equal(h.ctx.state.files[0].source, 'google-drive');
  assert.equal(h.requests.filter(r => r.url.endsWith('/import-drive')).length, 0);
  h.ctx.goStep(4); await settle();
  assert.equal(h.ctx.state.step, 4);
  assert.equal(h.ctx.state.files.length, 0);
  const importCall = h.requests.find(r => r.url.endsWith('/import-drive'));
  assert.ok(importCall);
  const body = JSON.parse(importCall.options.body);
  assert.equal(body.url, 'https://drive.google.com/file/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs/view');
  assert.equal(body.job_id, jobId);
});


test('switch role twice preserves account identity and queued CV drafts',async()=>{
  const h=harness({account:true});await settle();
  h.ctx.receiveFiles([new File(['draft'],'pending.pdf')]);
  const select=h.ctx.$('profile-role-select');
  select.handlers.change({target:{value:'HIRING_MANAGER'}});await settle();
  assert.equal(h.ctx.__currentUser.role,'HIRING_MANAGER');
  assert.equal(h.ctx.state.page,'candidates');
  assert.equal(h.ctx.state.files.length,0);
  select.handlers.change({target:{value:'RECRUITER'}});await settle();
  assert.equal(h.ctx.__currentUser.id,candidateId);
  assert.equal(h.ctx.__currentUser.role,'RECRUITER');
  assert.equal(h.ctx.state.page,'dashboard');
  assert.equal(h.ctx.state.files.length,1);
  assert.equal(h.ctx.state.files[0].name,'pending.pdf');
  assert.equal(h.requests.filter(r=>r.url.endsWith('/resumes/upload')).length,0);
});

test('persistent default hiring manager is saved and pre-filled for subsequent JDs', async () => {
  const h = harness({ account: true }); await settle();
  h.ctx.$('jd-edit-name').value = 'Backend Engineer';
  h.ctx.$('jd-edit-body').value = 'Python FastAPI PostgreSQL';
  h.ctx.$('jd-edit-status').value = 'active';
  h.ctx.$('jd-edit-manager-id').value = 'manager@company.com';
  const submitHandler = h.listeners.submit[0];
  submitHandler({ target: { id: 'jd-edit-form' }, preventDefault() {}, stopImmediatePropagation() {} });
  await settle();
  assert.equal(h.localMap.get(`default_hiring_manager:${candidateId}`), 'manager@company.com');
  const postCall = h.requests.find(r => r.url === '/api/v1/jobs' && r.options.method === 'POST');
  assert.ok(postCall);
  assert.equal(JSON.parse(postCall.options.body).hiring_manager_id, 'manager@company.com');
});

test('interview forward button forwards candidate to hiring manager', async () => {
  const h = harness({ account: true }); await settle();
  h.ctx.job().hiringManagerId = 'manager-123';
  const c = { id: candidateId, applicationId: appId, name: 'Alice', server: true, interviewScore: 4.5, forwardedToManager: false };
  h.ctx.candidates.push(c);
  h.ctx.interviewCandidateId = candidateId;
  const click = h.listeners.click[0];
  const btn = { id: 'interview-forward-btn', dataset: { action: 'interview-forward' } };
  click({ target: { closest: () => btn }, preventDefault() {}, stopImmediatePropagation() {} });
  await settle();
  const fwdCall = h.requests.find(r => r.url.includes(`/applications/${appId}/forward`));
  assert.ok(fwdCall);
  assert.equal(c.forwardedToManager, true);
});

test('scoring interview question updates candidate interviewScore', async () => {
  const h = harness({ account: true }); await settle();
  const c = {
    id: candidateId,
    applicationId: appId,
    server: true,
    interviewScore: null,
    serverQuestions: {
      1: [{ id: 'q1', score: null }],
    },
  };
  h.ctx.candidates.push(c);
  h.ctx.interviewCandidateId = candidateId;
  h.ctx.interviewLevel = 1;
  await h.ctx.setInterviewQuestionScore(0, 4);
  await settle();
  assert.equal(c.interviewScore, 4);
});

test('opening a candidate from another JD switches context before rendering', async () => {
  const second='20000000-0000-4000-8000-000000000001';
  const h=harness({account:true,extraJobs:[{id:second,title:'Second JD',body:'Other requirements',status:'OPEN'}]});
  await settle();
  const fetch=h.ctx.fetch;
  h.ctx.fetch=async (url,options)=>url===`/api/v1/jobs/${second}/candidates`
    ? {ok:true,status:200,headers:new Headers({'content-type':'application/json'}),json:async()=>[{application_id:appId,resume_id:resumeId,candidate_id:candidateId,candidate_name:'Second candidate',recruiter_status:'SHORTLIST',job_title:'Second JD'}]}
    : fetch(url,options);
  h.ctx.candidates.push({id:appId,applicationId:appId,jobId:second,server:true});
  await h.ctx.openCv(appId);
  assert.equal(h.ctx.openedCv.jobId,second);
  assert.equal(h.ctx.openedCv.id,appId);
});

test('manager fresh login loads summaries for every delivered JD', async () => {
  const second='20000000-0000-4000-8000-000000000001';
  const h=harness({account:true,initialRole:'HIRING_MANAGER',managerJobs:true,extraJobs:[{id:second,title:'Second',body:'Requirements',status:'OPEN'}]});
  await settle();
  assert.ok(h.requests.some(r=>r.url===`/api/v1/jobs/${second}/candidates`));
});

test('saving an existing JD without recipient does not apply account default', async () => {
  const h=harness({account:true,storage:new Map([[`default_hiring_manager:${candidateId}`,'someone@test.invalid']])});
  await settle();
  h.ctx.job().hiringManagerId=null;
  const button={dataset:{action:'confirm-jd'}};
  h.listeners.click[0]({target:{closest:()=>button},preventDefault(){},stopImmediatePropagation(){}});
  await settle();
  const put=h.requests.find(r=>r.url===`/api/v1/jobs/${jobId}` && r.options.method==='PUT');
  assert.ok(put);
  assert.equal(JSON.parse(put.options.body).hiring_manager_id,null);
});

test('opening a same-JD summary waits for CV details before rendering', async () => {
  const h=harness({account:true}); await settle();
  h.ctx.candidates.push({id:appId,applicationId:appId,jobId,server:true});
  const fetch=h.ctx.fetch;
  let release;
  const pending=new Promise(resolve=>release=resolve);
  h.ctx.fetch=async (url,options)=>{
    if(url===`/api/v1/jobs/${jobId}/candidates`)return {ok:true,status:200,headers:new Headers({'content-type':'application/json'}),json:async()=>[{application_id:appId,candidate_id:candidateId,resume_id:resumeId,fit_score:80,recruiter_status:'SHORTLIST'}]};
    if(url===`/api/v1/applications/${appId}/screening`){await pending;return {ok:true,status:200,headers:new Headers({'content-type':'application/json'}),json:async()=>({fit_score:80,cv_text:'Loaded CV',criteria:[]})};}
    return fetch(url,options);
  };
  const opening=h.ctx.openCv(appId); await settle();
  assert.equal(h.ctx.openedCv,undefined);
  release(); await opening;
  assert.equal(h.ctx.openedCv.id,appId);
  assert.equal(h.ctx.candidate(appId).detail.cv_text,'Loaded CV');
});

test('real interview summary uses application identity and actual answer count',()=>{
  const html=fs.readFileSync('frontend/index.html','utf8');
  const start=html.indexOf('function candidateHubInterview(c){');
  const source=html.slice(start,html.indexOf('\n',start));
  const ctx={state:{currentJdId:jobId},allInterviewResultEntries:()=>[{jobId,candidateId:appId}],interviewScoreStats:()=>({answered:2,average:4.5})};
  vm.createContext(ctx);vm.runInContext(source,ctx);
  assert.equal(ctx.candidateHubInterview({id:appId,candidateId,jobId}).answered,2);
  ctx.allInterviewResultEntries=()=>[];
  assert.equal(ctx.candidateHubInterview({id:appId,candidateId,jobId,interviewScore:4.5,interviewAnswered:7}).answered,7);
});
