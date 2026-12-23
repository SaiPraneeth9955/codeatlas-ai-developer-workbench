import { useEffect, useState } from 'react'
import { Activity, ArrowUpRight, BookOpen, Check, Database, Play } from 'lucide-react'
import { api, short, type Citation, type Migration, type Schema, type Study, type Template, type TemplateRun, type Trial } from './api'
import { Blank, Code, date, Message, useJob } from './common'

export function Prompts({repository,locate}: {repository:string;locate:(citation:Citation)=>void}) {
  const [templates,setTemplates]=useState<Template[]>([])
  const [history,setHistory]=useState<TemplateRun[]>([])
  const [selected,setSelected]=useState<Template|null>(null)
  const [name,setName]=useState('')
  const [category,setCategory]=useState('')
  const [template,setTemplate]=useState('')
  const [query,setQuery]=useState('')
  const [vars,setVars]=useState<Record<string,string>>({})
  const [run,setRun]=useState<TemplateRun|null>(null)
  const [mode,setMode]=useState('template')
  const [parent,setParent]=useState<string|null>(null)
  const job=useJob()
  function pick(item:Template|null,duplicate=false) {
    setSelected(duplicate?null:item);setParent(duplicate?null:(item?.id??null))
    setName((item?.name??'')+(duplicate?' copy':''));setCategory(item?.category??'')
    setTemplate(item?.template??'');setVars(item?.example??{});setRun(null);setMode('template')
  }
  useEffect(()=>{
    void job.run('Loading templates',()=>api<{templates:Template[];runs:TemplateRun[]}>('/workbench/prompts'))
      .then(data=>{if(data){setTemplates(data.templates);setHistory(data.runs);pick(data.templates[0]??null)}})
  },[])
  async function save() {
    const result=await job.run('Saving prompt version',()=>api<Template>('/workbench/prompts',{name,category,template,parent}))
    if(result){setTemplates(prev=>[result,...prev]);pick(result)}
  }
  async function execute(){
    if(!selected) return
    const result=await job.run('Running template with local model',()=>api<TemplateRun>('/workbench/prompts/'+selected.id+'/run',{repo:repository,variables:vars}))
    if(result){setHistory(prev=>[result,...prev]);setRun(result)}
  }
  const current=selected?history.filter(item=>item.template_id===selected.id):[]
  const predecessor=templates.find(item=>item.id===selected?.parent)
  const pinned=selected&&selected.template===template&&selected.name===name&&selected.category===category
  return <section className="studio prompts" aria-label="Prompt library">
    <aside className="studio-sidebar"><div className="section-label">Templates</div>
      <div className="sidebar-controls"><button className="secondary" onClick={()=>pick(null)}>New template</button>
      <input aria-label="Filter templates" placeholder="Filter templates" value={query} onChange={event=>setQuery(event.target.value)}/></div>
      <div className="list-stack">{templates.filter(item=>(item.name+' '+item.category).toLowerCase().includes(query.toLowerCase())).map(item=>
        <button key={item.id} aria-current={item.id===selected?.id?'true':undefined} onClick={()=>pick(item)}>
          <BookOpen size={15}/><span>{item.name}<small>{item.category} · v{item.version}</small></span>
        </button>)}</div>
    </aside>
    <div className="studio-main"><header className="studio-head"><span className="micro">Prompts / Template library</span>
      <h1>{selected?.name??'New engineering template'}</h1>
      <p>Versioned instructions and source-grounded output.</p></header>
      <div className="work-content"><Message text={job.error}/><p role="status" className="job-status">{job.busy}</p>
        <div className="view-tabs">{['template','schema','versions'].map(tab=><button key={tab} aria-pressed={mode===tab} onClick={()=>setMode(tab)}>{tab}</button>)}</div>
        {mode==='template'?<div className="workspace-form">
          <div className="form-cols"><label>Name<input value={name} maxLength={80} onChange={event=>setName(event.target.value)}/></label>
          <label>Category<input value={category} maxLength={55} onChange={event=>setCategory(event.target.value)}/></label></div>
          <label>Instruction<textarea className="mono" rows={8} maxLength={2500} value={template} onChange={event=>setTemplate(event.target.value)}/></label>
          <p className="micro">Use variables such as <code>{'{symbol}'}</code> in the instructions.</p>
          <div className="button-group"><button className="primary" disabled={!!job.busy||!name.trim()||!category.trim()||!template.trim()||!!pinned} onClick={save}>
            {parent?'Save next version':'Create template'}</button>
          {selected&&<button className="secondary" onClick={()=>pick(selected,true)}>Duplicate</button>}</div>
        </div>:mode==='schema'?<Code text={selected?JSON.stringify(selected.output_schema,null,2):'Save the template to view its output schema.'}/>:
        predecessor?<div className="comparison"><div><h3>Previous · v{predecessor.version}</h3><Code text={predecessor.template}/></div>
          <div><h3>Selected · v{selected?.version}</h3><Code text={selected?.template??''}/></div></div>:
        <Blank title="This template has no ancestor"/>}
      </div>
    </div>
    <aside className="studio-sidebar"><div className="pane-heading"><Play size={15}/><h2>Execute version</h2></div>
      <div className="inspector-body">
        {selected?<div className="scope"><p className="micro">v{selected.version} · {selected.model}</p>
          {selected.variables.map(key=><label key={key}>{key}<input value={vars[key]??''}
            onChange={event=>setVars(prev=>({...prev,[key]:event.target.value}))} maxLength={350}/></label>)}
          <button className="primary" disabled={!!job.busy||!pinned||selected.variables.some(key=>!vars[key]?.trim())}
            onClick={execute}>Run template</button></div>:<p className="muted">Save a version to run it.</p>}
        <h3>Execution history</h3>
        {!current.length&&<p className="muted">No runs for this version.</p>}
        <div className="list-stack">{current.map(item=><button key={item.id} onClick={()=>setRun(item)}>
          <span>{date(item.created)}<small>{item.inference.duration_ms} ms</small></span></button>)}</div>
        {run&&<section className="answer"><p>{run.output.summary}</p><ul>{run.output.items.map((item,i)=><li key={i}>{item}</li>)}</ul>
          {run.evidence.map((item,i)=><button key={i} className="citation" onClick={()=>locate(item)}><code>{item.path}:{item.start}–{item.end}</code><ArrowUpRight size={13}/></button>)}</section>}
      </div>
    </aside>
  </section>
}

const formatSchema=(items:Schema[])=>items.map(item=>item.sql.replace(/, (?=[a-z_"])/gi, ',\n  ')).join('\n\n')
const migrationBase='/workbench/migrations'
export function Migrations() {
  const [schema,setSchema]=useState<Schema[]>([])
  const [proposals,setProposals]=useState<Migration[]>([])
  const [selected,setSelected]=useState<Migration|null>(null)
  const [task,setTask]=useState('')
  const [name,setName]=useState('tracking_note')
  const [operation,setOperation]=useState('add_column')
  const [column,setColumn]=useState('destination')
  const [dataType,setDataType]=useState('TEXT')
  const [value,setValue]=useState('')
  const job=useJob()
  useEffect(()=>{
    void job.run('Loading schema',()=>api<{schema:Schema[];proposals:Migration[]}>(migrationBase))
      .then(data=>{if(data){setSchema(data.schema);setProposals(data.proposals);setSelected(data.proposals[0]??null)}})
  },[])
  function update(next:Migration){setSelected(next);setProposals(prev=>prev.some(item=>item.id===next.id)?
    prev.map(item=>item.id===next.id?next:item):[next,...prev])}
  async function create(ai:boolean){
    const result=await job.run(ai?'Generating structured migration':'Preparing migration',()=>api<Migration>(
      migrationBase+(ai?'/generate':''),ai?{task,intent:{operation:'add_column',name,data_type:dataType}}:{name,operation,source_column:column,data_type:dataType,value}))
    if(result) update(result)
  }
  async function validate(){
    if(!selected)return
    const result=await job.run('Checking disposable database',()=>api<Migration>(migrationBase+'/'+selected.id+'/verify',{}))
    if(result) update(result)
  }
  async function review(approve:boolean) {
    if(!selected)return
    const result=await job.run('Recording migration decision',()=>api<Migration>(migrationBase+'/'+selected.id+'/review',{approve}))
    if(result) update(result)
  }
  return <section className="studio migrations" aria-label="Migration Studio">
    <div className="studio-main"><header className="studio-head">
      <span className="micro"><Database size={14}/> Parcel Ledger / Disposable SQLite snapshot</span><h1>Migration Studio</h1>
    </header>
      <div className="work-content">
        <Message text={job.error}/><p role="status" className="job-status">{job.busy}</p>
        <div className="migration-picker"><label>Candidate <select aria-label="Migration candidate" value={selected?.id??''} onChange={event=>setSelected(proposals.find(item=>item.id===event.target.value)??null)}>
          <option value="">New migration</option>{proposals.map(item=><option key={item.id} value={item.id}>{item.proposal.name} · {short(item.id)}</option>)}
        </select></label></div>
        <div className="comparison"><div><h2>Current schema</h2><Code text={formatSchema(selected?.verification?.before??schema)}/></div>
          <div><h2>Proposed schema</h2>{selected?.verification?<Code text={formatSchema(selected.verification.after)}/>:
            <Blank title="Awaiting verification">Validate a candidate to inspect its resulting schema.</Blank>}</div></div>
        <h2 className="body-heading">SQL preview</h2>
        {selected?<Code text={selected.sql.map(item=>item+';').join('\n')}/>:<Blank title="Create a migration candidate"/>}
        {selected?.verification&&<section className="evidence-strip" aria-label="Migration verification">
          <span><Check size={15}/> Rows {selected.verification.rows_before} → {selected.verification.rows_after}</span>
          <span>Integrity {selected.verification.integrity?'passed':'failed'}</span>
          <span>Foreign keys {selected.verification.foreign_keys?'passed':'failed'}</span>
          <span>Rollback {selected.verification.rollback_verified?'verified':'unverified'}</span>
        </section>}
      </div>
    </div>
    <aside className="studio-sidebar"><div className="pane-heading"><Database size={15}/><h2>Migration controls</h2></div>
      <div className="inspector-body">
        {!selected?<><div className="scope">
          <label>Operation<select value={operation} onChange={event=>setOperation(event.target.value)}>
            <option value="add_column">Add nullable column</option><option value="create_index">Create index</option>
            <option value="create_related_table">Create related table</option><option value="backfill">Add and backfill column</option></select></label>
          <label>Object name<input value={name} onChange={event=>setName(event.target.value)} maxLength={40}/></label>
          {operation==='add_column'&&<label>Column type<select value={dataType} onChange={event=>setDataType(event.target.value)}><option>TEXT</option><option>INTEGER</option></select></label>}
          {operation==='create_index'&&<label>Source column<select value={column} onChange={event=>setColumn(event.target.value)}><option>destination</option><option>weight_grams</option></select></label>}
          {operation==='backfill'&&<label>Backfill value<input value={value} onChange={event=>setValue(event.target.value)} maxLength={80}/></label>}
          <button className="primary" disabled={!!job.busy||!name.trim()} onClick={()=>create(false)}>Prepare SQL</button>
        </div><div className="scope divided"><label>Describe a migration<textarea rows={3} maxLength={500} value={task} onChange={event=>setTask(event.target.value)}/></label>
          <button className="secondary" disabled={!!job.busy||task.trim().length<4||operation!=='add_column'||!name.trim()} onClick={()=>create(true)}>Generate nullable-column SQL</button></div></>:
        <div className="scope"><h3>{selected.proposal.name}</h3><p>Risk assessment · {selected.risk}</p>
          {selected.inference&&<p className="micro">{selected.inference.model}</p>}
          {selected.decision?<p role="status">Decision · {selected.decision.approved?'Approved':'Rejected'}</p>:<>
            <button className="primary" disabled={!!job.busy} onClick={validate}>Validate on snapshot</button>
            <button className="secondary" disabled={!!job.busy||selected.verification?.status!=='passed'} onClick={()=>review(true)}>Approve migration</button>
            <button className="secondary" disabled={!!job.busy} onClick={()=>review(false)}>Reject migration</button></>}
        </div>}
      </div>
    </aside>
  </section>
}

const velocityBase='/workbench/velocity'
type VelocityData={automated:Trial[];human:Study[];tasks:Record<string,string>}
const conditions=[['direct','Direct generation'],['grounded','Repository-grounded'],['grounded_verified','Grounded with verification and repair']]
export function Velocity(){
  const [data,setData]=useState<VelocityData>({automated:[],human:[],tasks:{}})
  const [view,setView]=useState('automated')
  const [participant,setParticipant]=useState('')
  const [task,setTask]=useState('parcel-rating')
  const [condition,setCondition]=useState('manual')
  const [review,setReview]=useState('0')
  const [revisions,setRevisions]=useState('0')
  const [candidate,setCandidate]=useState('')
  const job=useJob()
  const reload=()=>api<VelocityData>(velocityBase).then(setData)
  useEffect(()=>{void job.run('Loading experiments',reload)},[])
  async function start(){await job.run('Starting study session',async()=>{await api(velocityBase+'/start',{participant,task,condition});await reload()})}
  async function finish(id:string,outcome:string){await job.run('Recording outcome',async()=>{
    await api(velocityBase+'/'+id+'/finish',{outcome,review_seconds:Number(review),revisions:Number(revisions),candidate:candidate||null});await reload()
  })}
  return <section className="studio velocity" aria-label="Velocity Lab">
    <div className="studio-main"><header className="studio-head"><span className="micro"><Activity size={14}/> Engineering experiments</span>
      <h1>Velocity Lab</h1><p>Measured outcomes from controlled software changes.</p></header>
      <div className="work-content"><Message text={job.error}/><p className="job-status" role="status">{job.busy}</p>
        <div className="view-tabs"><button aria-pressed={view==='automated'} onClick={()=>setView('automated')}>Automated evaluation</button>
          <button aria-pressed={view==='human'} onClick={()=>setView('human')}>Human study</button></div>
        {view==='automated'?<>
          <div className="table-scroll"><table><caption>Acceptance by generation condition</caption><thead>
            <tr><th>Condition</th><th>Accepted / completed</th><th>Mean elapsed</th></tr></thead><tbody>
            {conditions.map(([key,label])=>{const rows=data.automated.filter(item=>item.condition===key);return <tr key={key}>
              <td>{label}</td><td>{rows.filter(item=>item.status==='passed').length} / {rows.length}</td>
              <td>{rows.length?(rows.reduce((sum,item)=>sum+item.duration_ms,0)/rows.length/1000).toFixed(2)+' s':'—'}</td>
            </tr>})}</tbody></table></div>
          <div className="table-scroll"><table><caption>Task-level run evidence</caption><thead>
            <tr><th>Task</th><th>Condition</th><th>Outcome</th><th>Attempts</th><th>Duration</th><th>Patch</th></tr></thead>
            <tbody>{data.automated.map(item=><tr key={item.id}><td>{item.task}</td><td>{conditions.find(([key])=>key===item.condition)?.[1]}</td>
              <td title={item.detail}>{item.status}</td><td>{item.attempts}</td><td>{(item.duration_ms/1000).toFixed(2)} s</td><td><code>{item.patch?short(item.patch):'—'}</code></td></tr>)}</tbody></table></div>
          {!data.automated.length&&<Blank title="No measured runs yet"/>}
        </>:<>
          <div className="table-scroll"><table><caption>Human sessions · {data.human.filter(item=>item.outcome).length} recorded outcomes</caption>
            <thead><tr><th>Participant</th><th>Task</th><th>Condition</th><th>Elapsed</th><th>Outcome</th></tr></thead>
            <tbody>{data.human.map(item=><tr key={item.id}><td>{item.participant}</td><td>{item.task}</td><td>{item.condition}</td>
              <td>{item.elapsed_seconds===undefined?'Running':item.elapsed_seconds+' s'}</td>
              <td>{item.outcome?(item.outcome+' · '+(item.candidate_outcome??'unverified')):
                <div className="button-group"><button className="secondary" onClick={()=>finish(item.id,'completed')} disabled={!!job.busy}>Complete</button>
                  <button className="secondary" onClick={()=>finish(item.id,'abandoned')} disabled={!!job.busy}>Abandon</button></div>}</td></tr>)}</tbody>
          </table></div>{!data.human.length&&<Blank title="Human measurements pending">Record a session when a participant is ready.</Blank>}
        </>}
      </div>
    </div>
    <aside className="studio-sidebar"><div className="pane-heading"><Activity size={15}/><h2>{view==='human'?'Record a session':'Study protocol'}</h2></div>
      <div className="inspector-body">
        {view==='human'?<div className="scope">
          <label>Participant alias<input value={participant} maxLength={32} onChange={event=>setParticipant(event.target.value)}/></label>
          <label>Matched task<select value={task} onChange={event=>setTask(event.target.value)}>
            {Object.entries(data.tasks).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label>
          <label>Condition<select value={condition} onChange={event=>setCondition(event.target.value)}><option value="manual">Manual</option><option value="assisted">AI assisted</option></select></label>
          <button className="primary" disabled={!participant.trim()||!!job.busy} onClick={start}>Start timing</button>
          <hr/><h3>Outcome details</h3>
          <label>Review seconds<input type="number" min="0" max="86400" value={review} onChange={event=>setReview(event.target.value)}/></label>
          <label>Revisions<input type="number" min="0" max="100" value={revisions} onChange={event=>setRevisions(event.target.value)}/></label>
          <label>Candidate ID (optional)<input value={candidate} maxLength={40} onChange={event=>setCandidate(event.target.value)}/></label>
        </div>:<><h3>Controlled patch tasks</h3><p>Each condition uses the same source snapshot, local model, and independent acceptance checks.</p>
          <h3>Interpretation</h3><p>Elapsed time includes local inference and any applicable runner checks. This pilot measures model workflows on two fixtures.</p>
          <h3>Human study</h3><p>{data.human.filter(item=>item.outcome).length} completed or abandoned sessions recorded.</p></>}
      </div>
    </aside>
  </section>
}
