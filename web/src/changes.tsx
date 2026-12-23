import { useEffect, useState } from 'react'
import { ArrowUpRight, Check, FileDiff, GitBranch, GitCommitHorizontal, Play, ShieldCheck } from 'lucide-react'
import { api, short, type Citation, type Overview, type Patch, type Plan } from './api'
import { Blank, Code, FileIcon, Message, useJob } from './common'

const base='/workbench/changes'
const stages=['Investigate','Plan','Generate','Verify','Decide']
type Records={plans:Plan[];patches:Patch[]}
export function Changes({overview,locate}: {overview:Overview;locate:(citation:Citation)=>void}) {
  const [records,setRecords]=useState<Records>({plans:[],patches:[]})
  const [planId,setPlanId]=useState('')
  const [patchId,setPatchId]=useState('')
  const [task,setTask]=useState('')
  const [scope,setScope]=useState<string[]>([])
  const [file,setFile]=useState('')
  const [note,setNote]=useState('')
  const [active,setActive]=useState('diff')
  const [exported,setExported]=useState('')
  const [revising,setRevising]=useState(false)
  const job=useJob()

  useEffect(()=>{
    let live=true
    api<Records>(base+'?repo='+encodeURIComponent(overview.id)).then(data=>{
      if(!live) return
      setRecords(data)
      const existing=data.patches[0]
      if(existing){setPlanId(existing.plan_id);setPatchId(existing.id);setFile(Object.keys(existing.files)[0])}
      else if(data.plans[0]) selectPlan(data.plans[0])
    }).catch(()=>{if(live) void job.run('Loading changes',()=>api<Records>(base+'?repo='+overview.id).then(setRecords))})
    return ()=>{live=false}
  },[overview.id])
  const plan=records.plans.find(item=>item.id===planId)
  const patch=records.patches.find(item=>item.id===patchId)
  const selectedFile=patch&&(Object.hasOwn(patch.files,file)?file:Object.keys(patch.files)[0])
  const stage=patch?.decision?4:patch?.verification?4:patch?3:plan?1:0
  const deltas=patch?.diff.split('\n').filter(line=>/^[+-](?![+-]{2})/.test(line))??[]
  const diff=patch?.diff.split(/(?=^--- a\/)/m).find(segment=>segment.startsWith('--- a/'+selectedFile+'\n'))??patch?.diff??''

  function selectPlan(item:Plan) {
    setPlanId(item.id);setPatchId('');setScope([...new Set(item.evidence.map(ref=>ref.path))]
      .filter(path=>!path.endsWith('.sql')).slice(0,2));setActive('plan');setRevising(false)
  }
  function selectPatch(item:Patch) {
    setPlanId(item.plan_id);setPatchId(item.id);setFile(Object.keys(item.files)[0]);setActive('diff')
    setNote('');setExported('');setScope(Object.keys(item.files));setRevising(false)
  }
  function patchUpdate(next:Patch){
    setRecords(previous=>({...previous,patches:previous.patches.some(item=>item.id===next.id)
      ?previous.patches.map(item=>item.id===next.id?next:item):[next,...previous.patches]}))
  }
  async function create(event:React.FormEvent) {
    event.preventDefault()
    const result=await job.run('Building grounded plan',()=>api<Plan>(base+'/plans',{repo:overview.id,text:task}))
    if(result){setRecords(previous=>({...previous,plans:[result,...previous.plans]}));selectPlan(result)}
  }
  async function generate(){
    if(!plan) return
    const result=await job.run('Generating candidate',()=>api<Patch>(base+'/plans/'+plan.id+'/generate',{
      paths:scope,previous:revising?patch?.id:null,feedback:revising?note:'',
    }))
    if(result){patchUpdate(result);selectPatch(result)}
  }
  async function verify() {
    if(!patch) return
    const result=await job.run('Running isolated baseline and candidate checks',()=>api<Patch>(
      base+'/patches/'+patch.id+'/verify',{digest:patch.digest}))
    if(result){patchUpdate(result);setActive('verification')}
  }
  async function review(action:'approve'|'reject'|'revise') {
    if(!patch) return
    const result=await job.run('Recording review',()=>api<Patch>(base+'/patches/'+patch.id+'/review',{
      digest:patch.digest,action,note,
    }))
    if(result){patchUpdate(result);if(action==='revise')setRevising(true)}
  }
  async function copy(){
    if(!patch) return
    const result=await job.run('Writing disposable workspace',()=>api<{workspace:string}>(base+'/patches/'+patch.id+'/export',{digest:patch.digest}))
    if(result)setExported(result.workspace)
  }

  return <section className="studio changes" aria-label="Change review workspace">
    <aside className="studio-sidebar">
      <div className="section-label">Change sets</div>
      <button className="secondary sidebar-new" onClick={()=>{setPlanId('');setPatchId('');setTask('');setRevising(false)}}>New change</button>
      <div className="list-stack">{records.plans.map(item=><button aria-current={item.id===planId&&!patch?'true':undefined}
        onClick={()=>selectPlan(item)} key={item.id}><GitBranch size={14}/><span title={item.plan.objective} className="clamp-two">{item.plan.objective}</span></button>)}</div>
      <div className="section-label divided">Revision history</div>
      <div className="list-stack">{records.patches.map(item=><button aria-current={item.id===patchId?'true':undefined}
        key={item.id} onClick={()=>selectPatch(item)}><GitCommitHorizontal size={15}/><span title={item.summary}><span className="clamp-two">{item.summary}</span><small>{short(item.digest)} · {item.decision?.action??item.verification?.status??'candidate'}</small></span></button>)}</div>
      {patch&&<><div className="section-label divided">Changed files</div><div className="list-stack">
        {Object.keys(patch.files).map(path=><button key={path} aria-current={path===selectedFile?'true':undefined}
          onClick={()=>{setFile(path);setActive('diff')}}><FileIcon path={path}/><span>{path}</span></button>)}
      </div></>}
    </aside>
    <div className="studio-main">
      <header className="studio-head"><div className="micro"><FileDiff size={14}/> Changes / {overview.id}</div>
        <h1>{patch?.summary??plan?.plan.objective??'Plan a repository change'}</h1></header>
      <ol className="lifecycle" aria-label="Change lifecycle">{stages.map((name,i)=>
        <li key={name} aria-current={i===stage?'step':undefined}><span>{i<stage?<Check size={12}/>:i+1}</span>{name}</li>)}</ol>
      <div className="work-content">
        <Message text={job.error}/><p role="status" className="job-status">{job.busy}</p>
        {!plan?<form className="workspace-form" onSubmit={create}>
          <label htmlFor="change-task">Engineering task</label><textarea id="change-task" rows={5} value={task} maxLength={1000}
            onChange={event=>setTask(event.target.value)} placeholder={overview.id==='parcel-ledger'?'Round fractional shipment weights up while keeping existing validation.':'Prevent delivery retries once the configured attempt budget is exhausted.'}/>
          <button className="primary" disabled={task.trim().length<3||!!job.busy}>Generate grounded plan</button>
        </form>:<>
          <div className="view-tabs" aria-label="Review surfaces">
            <button aria-pressed={active==='plan'} onClick={()=>setActive('plan')}>Plan</button>
            {patch&&<><button aria-pressed={active==='diff'} onClick={()=>setActive('diff')}>Diff</button>
              <button aria-pressed={active==='verification'} onClick={()=>setActive('verification')}>Verification</button></>}
          </div>
          {active==='plan'&&<div className="plan-body">
            <p>{plan.task}</p>
            <h2>Proposed implementation</h2><ol>{plan.plan.steps.map(item=><li key={item}>{item}</li>)}</ol>
            <h2>Required checks</h2><ul>{plan.plan.checks.map(item=><li key={item}>{item}</li>)}</ul>
            {plan.plan.risks.length>0&&<><h2>Risks and assumptions</h2><ul>{plan.plan.risks.map(item=><li key={item}>{item}</li>)}</ul></>}
            <h2>Source evidence</h2>
            {plan.evidence.map((item,i)=><button className="citation" key={i} onClick={()=>locate(item)}>
              <FileIcon path={item.path}/><code>{item.path}:{item.start}–{item.end}</code><ArrowUpRight size={13}/>
            </button>)}
          </div>}
          {patch&&active==='diff'&&<>
            <div className="diff-heading"><FileDiff size={15}/><code>{selectedFile}</code><span className="diff-add">+{deltas.filter(line=>line[0]==='+').length}</span><span className="diff-remove">−{deltas.filter(line=>line[0]==='-').length}</span></div>
            <Code text={diff} diff/>
            {!!patch.verification?.findings.filter(item=>item.path===selectedFile).length&&
              <div className="findings">{patch.verification.findings.filter(item=>item.path===selectedFile).map((item,i)=>
                <p key={i}><strong>{item.level} · candidate line {item.line}</strong> {item.message}</p>)}</div>}
          </>}
          {patch&&active==='verification'&&(patch.verification?<section className="verification">
            <div className="evidence-summary"><ShieldCheck size={16}/><strong>{patch.verification.status}</strong><span>Ruff · {patch.verification.lint}</span></div>
            {patch.verification.findings.map((finding,i)=><p key={i} className="finding"><strong>{finding.rule}</strong> {finding.path}:{finding.line} · {finding.message}</p>)}
            {(['baseline','candidate'] as const).map(kind=><details key={kind} open>
              <summary>{kind} · {patch.verification?.[kind].status} · exit {patch.verification?.[kind].exit_code??'—'}</summary>
              <pre>{patch.verification?.[kind].log}</pre>
            </details>)}</section>:<Blank title="Verification pending">Run the restricted container checks from the revision inspector.</Blank>)}
        </>}
      </div>
    </div>
    <aside className="studio-sidebar review-side">
      <div className="pane-heading"><ShieldCheck size={16}/><h2>{patch?'Revision inspector':'Change scope'}</h2></div>
      <div className="inspector-body">
        <dl><dt>Repository</dt><dd>{overview.id}</dd><dt>Base snapshot</dt><dd><code>{short(patch?.base??overview.revision)}</code></dd>
          {patch&&<><dt>Candidate</dt><dd><code>{short(patch.digest)}</code></dd><dt>Model</dt><dd>{patch.inference.model}</dd>
            <dt>Prompt</dt><dd>{patch.inference.prompt_version}</dd></>}</dl>
        {plan&&(!patch||revising)&&<div className="scope">
          <h3>Approved file scope</h3>
          {overview.files.filter(item=>!item.path.endsWith('.sql')).map(item=><label key={item.path}>
            <input type="checkbox" checked={scope.includes(item.path)} disabled={scope.length>=4&&!scope.includes(item.path)}
              onChange={event=>setScope(current=>event.target.checked?[...current,item.path]:current.filter(path=>path!==item.path))}/>
            <code>{item.path}</code>
          </label>)}
          {revising&&<label>Revision instructions<textarea value={note} onChange={event=>setNote(event.target.value)} maxLength={600}/></label>}
          <button className="primary" disabled={!scope.length||!!job.busy} onClick={generate}>{revising?'Generate next revision':'Confirm scope and generate'}</button>
        </div>}
        {patch&&!revising&&(patch.decision?<div className="review-actions">
          <h3>Decision · {patch.decision.action}</h3>{patch.decision.note&&<p>{patch.decision.note}</p>}
          {patch.decision.action==='approve'&&<button className="primary" onClick={copy} disabled={!!job.busy}>Export approved snapshot</button>}
          {patch.decision.action==='revise'&&<button className="primary" onClick={()=>{setRevising(true);setNote(patch.decision?.note??'')}}>Prepare another revision</button>}
          {exported&&<p role="status">Workspace <code>{exported}</code></p>}
        </div>:<div className="review-actions">
          <button className="primary" disabled={!!job.busy} onClick={verify}><Play size={14}/> Run verification</button>
          <h3>Human decision</h3><label htmlFor="review-note">Reviewer note</label>
          <textarea id="review-note" rows={3} value={note} maxLength={600} onChange={event=>setNote(event.target.value)}/>
          <div className="button-group">
            <button className="secondary" disabled={!note.trim()||!!job.busy} onClick={()=>review('revise')}>Request revision</button>
            <button className="secondary" disabled={!note.trim()||!!job.busy} onClick={()=>review('reject')}>Reject</button>
          </div>
          <button className="primary" disabled={patch.verification?.status!=='passed'||!!job.busy} onClick={()=>review('approve')}>Approve this revision</button>
        </div>)}
      </div>
    </aside>
  </section>
}
