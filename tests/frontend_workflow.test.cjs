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

function harness() {
  const elements = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, {id, value:'', textContent:'', innerHTML:'', style:{},
      classList:{add(){},remove(){},toggle(){}}, addEventListener(){}, append(){}});
    return elements.get(id);
  };
  const listeners = {};
  const requests = [];
  const notices = [];
  let uploaded = false, scored = false, failScreening = false, processingFailed = false;
  const ctx = {
    console, Headers, FormData, File, Blob, crypto:webcrypto, setTimeout, clearTimeout,
    sessionStorage:{getItem:()=> 'test-token',setItem(){},removeItem(){}},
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
    goStep:n=>ctx.state.step=n,
    activateJd:id=>{ctx.state.currentJdId=id;},
    getInterviewResult:()=>({levelScores:{},levelQuestionTexts:{}}),
    fetch:async (url, options={}) => {
      requests.push({url,options});
      let data = {};
      let status = 200;
      if (url==='/health') data={status:'ok',ai_mode:'demo'};
      else if (url==='/api/v1/talent-pool') data=[];
      else if (url==='/api/v1/jobs' && !options.method) data=[{id:jobId,title:'Backend',body:'Python SQL',status:'OPEN'}];
      else if (url===`/api/v1/jobs/${jobId}`) data={id:jobId};
      else if (url.endsWith('/criteria') && !options.method) data={confirmed:true,criteria:{required_skills:['Python'],preferred_skills:[],experience_requirements:[],education_requirements:[]}};
      else if (url.endsWith('/candidates')) data=uploaded?[{candidate_id:candidateId,application_id:appId,resume_id:resumeId,candidate_name:'Demo',candidate_email:'test@example.test',job_title:'Backend',fit_score:scored?0:null,recruiter_status:'PENDING'}]:[];
      else if (url==='/api/v1/resumes/upload') {uploaded=true;data={application_id:appId,resume_id:resumeId};}
      else if (url.endsWith('/process')) data=processingFailed?{status:'FAILED',error:'Unreadable CV'}:{status:'READY'};
      else if (url.endsWith('/screening') && options.method==='POST') {
        if (failScreening) {status=503;data={detail:'Temporary failure'};failScreening=false;}
        else {scored=true;data={status:'COMPLETED',fit_score:0};}
      } else if (url.endsWith('/screening')) data={fit_score:0,adjusted_score:0,criteria:[],cv_text:'Python',gaps:[]};
      else if (url.endsWith('/interviews')) data=[];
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
    'markBusy','markSaved','setSystemState','save','syncJobFields','closeJdEditor','navigate']) ctx[name]=()=>{};
  ctx.window=ctx;
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync('frontend/api.js','utf8'),ctx);
  return {ctx,requests,notices,listeners, failNextScreening:()=>failScreening=true, failProcessing:()=>processingFailed=true};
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
