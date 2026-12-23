import { useEffect, useState, type KeyboardEvent, type PointerEvent } from 'react'
import { ArrowDownRight, ArrowRight, ArrowUpRight, ChevronDown, ChevronRight, FileSearch, Folder, FolderOpen, GitBranch, Search, Sparkles, X } from 'lucide-react'
import { api, repoPath, short, type Answer, type Citation, type Hit, type Method, type Overview, type Source } from './api'
import { Blank, Code, FileIcon, Message, useJob } from './common'

type Node = { name:string; path:string; children?:Node[] }
function fileTree(paths:string[]) {
  const nodes:Node[]=[]
  for (const path of paths) {
    const parts=path.split('/')
    let level=nodes
    parts.forEach((name,index)=>{
      const current=parts.slice(0,index+1).join('/')
      if(index===parts.length-1){level.push({name,path:current});return}
      let folder=level.find(node=>node.name===name)
      if(!folder){folder={name,path:current,children:[]};level.push(folder)}
      level=folder.children ?? []
    })
  }
  return nodes
}

function Tree({items,active,open,depth=0}: {items:Node[];active:string;open:(path:string)=>void;depth?:number}) {
  return <ul className="tree">{items.map(item=><TreeItem key={item.path} item={item} active={active} open={open} depth={depth}/>)}</ul>
}
function TreeItem({item,active,open,depth}: {item:Node;active:string;open:(path:string)=>void;depth:number}) {
  const [expanded,setExpanded]=useState(depth===0)
  const padding={paddingInlineStart: 10+depth*15}
  return <li>{item.children?
    <><button aria-expanded={expanded} style={padding} onClick={()=>setExpanded(!expanded)}>
      {expanded?<ChevronDown size={13}/>:<ChevronRight size={13}/>}
      {expanded?<FolderOpen size={15}/>:<Folder size={15}/>}<span>{item.name}</span>
    </button>{expanded&&<Tree items={item.children} depth={depth+1} active={active} open={open}/>}</>:
    <button aria-current={active===item.path?'true':undefined} style={padding} onClick={()=>open(item.path)}>
      <span className="tree-spacer"/><FileIcon path={item.path}/><span>{item.name}</span>
    </button>}</li>
}

function Split({label,size,adjust,reverse=false}: {label:string;size:number;adjust:(width:number)=>void;reverse?:boolean}) {
  function move(event:PointerEvent<HTMLDivElement>){
    if(event.currentTarget.hasPointerCapture(event.pointerId)) adjust(size+event.movementX*(reverse?-1:1))
  }
  function keys(event:KeyboardEvent<HTMLDivElement>) {
    if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
      event.preventDefault()
      adjust(size+(event.key==='ArrowLeft'?-16:16)*(reverse?-1:1))
    }
  }
  return <div className="splitter" role="separator" aria-label={label} aria-orientation="vertical"
    aria-valuemin={reverse?250:156} aria-valuemax={reverse?480:360} aria-valuenow={size} tabIndex={0}
    onPointerDown={event=>event.currentTarget.setPointerCapture(event.pointerId)} onPointerMove={move} onKeyDown={keys}/>
}

const suggestions=['Where does the API validate a quote?','Which tests cover unsupported destinations?']
export function Explore({overview,path,activeCitation,open,onClose,editorTabs}: {
  overview:Overview;path:string;activeCitation:Citation|null;
  open:(path:string,citation?:Citation)=>void;onClose:(path:string)=>void;editorTabs:string[];
}) {
  const [source,setSource]=useState<Source|null>(null)
  const [sourceError,setSourceError]=useState('')
  const [query,setQuery]=useState('')
  const [answer,setAnswer]=useState<Answer|null>(null)
  const [hits,setHits]=useState<Hit[]>([])
  const [method,setMethod]=useState<Method>('hybrid')
  const [mode,setMode]=useState<'question'|'search'>('question')
  const [dock,setDock]=useState<'dependencies'|'results'>('dependencies')
  const [dockOpen,setDockOpen]=useState(true)
  const [compact,setCompact]=useState<'files'|'source'|'inspect'>('source')
  const [left,setLeft]=useState(232)
  const [right,setRight]=useState(338)
  const job=useJob()
  const selected=activeCitation?.path===path&&activeCitation.revision===overview.revision
    ? [activeCitation.start,activeCitation.end] as [number,number]:undefined

  useEffect(()=>{
    let current=true
    setSource(null)
    setSourceError('')
    if(path) api<Source>(repoPath(overview.id)+'/source?path='+encodeURIComponent(path)).then(data=>{
      if(current) setSource(data)
    }).catch(error=>{if(current) setSourceError(error.message)})
    return ()=>{current=false}
  },[overview.id,path])

  useEffect(()=>{
    if (source && selected) document.getElementById('line-'+selected[0])?.scrollIntoView({block:'nearest'})
  },[source,selected?.[0]])

  function select(path:string,citation?:Citation){open(path,citation);setCompact('source')}
  async function submit() {
    if(!query.trim()) return
    if(mode==='search'){
      const result=await job.run('Searching source',()=>api<Hit[]>(repoPath(overview.id)+'/search?q='+encodeURIComponent(query)+'&method='+method))
      if(result){setHits(result);setDock('results');setDockOpen(true);setCompact('source')}
      return
    }
    setAnswer(null)
    const result=await job.run('Waiting for the local model',()=>api<Answer>(
      repoPath(overview.id)+'/answer',{text:query,method,model:'qwen2.5-coder:3b'}))
    if(result) setAnswer(result)
  }
  const inbound=overview.relationships.filter(e=>e.target===path)
  const outbound=overview.relationships.filter(e=>e.source===path&&e.target)
  const declarations=overview.relationships.filter(e=>e.source===path&&!e.target)
  const visibleEdges = [...new Map([...inbound,...outbound,...declarations].map(edge=>[
    [edge.source,edge.line,edge.kind,edge.target??edge.label].join(':'),edge,
  ])).values()]
  function toCitation(path:string,start:number,end=start):Citation {
    return {path,start,end,symbol:null,revision:overview.revision}
  }

  return <section className={'explore compact-'+compact} aria-label="Repository workspace"
    style={{gridTemplateColumns:`${left}px 5px minmax(0,1fr) 5px ${right}px`}}>
    <div className="mobile-tabs" aria-label="Workspace panes">
      {(['files','source','inspect'] as const).map(p=><button key={p} aria-pressed={p===compact} onClick={()=>setCompact(p)}>
        {p==='inspect'?'Investigation':p==='source'?'Source':'Files'}
      </button>)}
    </div>
    <aside className="explorer">
      <div className="section-label"><span>Explorer</span><span className="subtle-count">{overview.files.length}</span></div>
      <div className="root-folder"><GitBranch size={14}/>{overview.id}</div>
      <Tree items={fileTree(overview.files.map(file=>file.path))} active={path} open={select}/>
      {source?.symbols.length ? <section className="symbol-list" aria-label="File symbols">
        <div className="section-label">Symbols</div>
        {source.symbols.map(symbol=><button key={symbol.name+symbol.start} onClick={()=>select(path,toCitation(path,symbol.start,symbol.end))}>
          <span className="symbol-mark">{symbol.kind==='class'?'◇':'ƒ'}</span><span>{symbol.name}</span><small>{symbol.start}</small>
        </button>)}
      </section>:null}
    </aside>
    <Split label="Resize Explorer" size={left} adjust={size=>setLeft(Math.min(360,Math.max(156,size)))}/>
    <div className="editor">
      <div className="editor-tabs" aria-label="Open files">{editorTabs.map(file=><div key={file} className={'editor-tab '+(file===path?'current':'')}>
        <button aria-current={file===path?'true':undefined} title={file} onClick={()=>select(file)}>
          <FileIcon path={file}/>{file.split('/').at(-1)}
        </button>
        <button title={'Close '+file} aria-label={'Close '+file} onClick={()=>onClose(file)}><X size={13}/></button>
      </div>)}</div>
      <div className="breadcrumbs" aria-label="File breadcrumb">{path.split('/').map((part,i)=><span key={i}>
        {i>0&&<ChevronRight size={13}/>}<span>{part}</span>
      </span>)}{source?.symbols.find(s=>s.start===selected?.[0])&&<span><ChevronRight size={13}/>{source.symbols.find(s=>s.start===selected?.[0])?.name}</span>}</div>
      <div className="editor-viewport">
        <Message text={sourceError}/>
        {source?<Code text={source.text} selected={selected} onLine={line=>select(path,toCitation(path,line))}/>:
          <Blank title={path?'Loading source':'Open a source file'}/>}
      </div>
      <section className={'dock '+(!dockOpen?'collapsed':'')} aria-label="Repository context">
        <div className="dock-tabs">
          <button aria-pressed={dockOpen&&dock==='dependencies'} onClick={()=>{setDock('dependencies');setDockOpen(true)}}><GitBranch size={14}/> Dependencies</button>
          <button aria-pressed={dockOpen&&dock==='results'} onClick={()=>{setDock('results');setDockOpen(true)}}><FileSearch size={14}/> Search results{hits.length>0?' · '+hits.length:''}</button>
          <button className="dock-toggle" aria-expanded={dockOpen} aria-label="Toggle repository context" onClick={()=>setDockOpen(!dockOpen)}>{dockOpen?<ChevronDown size={15}/>:<ChevronRight size={15}/>}</button>
        </div>
        {dockOpen&&<div className="dock-content">{dock==='dependencies'?<>
          <p className="micro">Static relationships for <code>{path}</code></p>
          {visibleEdges.length===0&&<p className="muted">No indexed relationships for this file.</p>}
          {visibleEdges.map((edge,i)=><button className="edge-row" key={i} onClick={()=>select(edge.source,toCitation(edge.source,edge.line))}>
            {edge.target===path?<ArrowDownRight size={14}/>:<ArrowUpRight size={14}/>}
            <code>{edge.source}:{edge.line}</code><ArrowRight size={13}/><code>{edge.target??edge.label}</code>
            <span className="edge-kind">{edge.target?'Resolved import':edge.kind==='route_decorator'?'Route decorator':'Unresolved import'}</span>
          </button>)}
        </>:hits.length===0?<Blank title="Search indexed source"><span>Use Code search in the investigation pane.</span></Blank>:
        hits.map((hit,i)=><button className="hit" key={i} onClick={()=>select(hit.path,hit)}>
          <FileIcon path={hit.path}/><code>{hit.path}:{hit.start}–{hit.end}</code><span>{hit.text.trim().split('\n')[0]}</span>
        </button>)}</div>}
      </section>
    </div>
    <Split label="Resize Investigation" size={right} adjust={size=>setRight(Math.min(480,Math.max(250,size)))} reverse/>
    <aside className="inspector">
      <div className="pane-heading"><Sparkles size={16}/><h2>Investigation</h2></div>
      <div className="inspector-body">
        <div className="segmented" aria-label="Investigation mode">
          <button aria-pressed={mode==='question'} onClick={()=>setMode('question')}>Ask repository</button>
          <button aria-pressed={mode==='search'} onClick={()=>setMode('search')}>Code search</button>
        </div>
        <form onSubmit={event=>{event.preventDefault();void submit()}}>
          <label className="field-label" htmlFor="query">{mode==='question'?'Question':'Search query'}</label>
          <textarea id="query" rows={3} maxLength={1200} value={query} onChange={event=>setQuery(event.target.value)}
            placeholder={mode==='question'?'How is a shipping quote calculated?':'Search symbols, paths, or source text'}/>
          <div className="form-actions">
            <select aria-label="Retrieval method" value={method} onChange={event=>setMethod(event.target.value as Method)}>
              <option value="hybrid">Hybrid</option><option value="lexical">Lexical</option><option value="semantic">Semantic</option>
            </select>
            <button type="submit" className="primary" disabled={!!job.busy||!query.trim()}>
              {mode==='question'?<Sparkles size={14}/>:<Search size={14}/>} {mode==='question'?'Ask':'Search'}
            </button>
          </div>
        </form>
        <div className="job-status" role="status">{job.busy}</div>
        <Message text={job.error}/>
        {answer?<section className="answer"><div className="section-label">Answer with source evidence</div>
          {answer.claims.map((claim,i)=><div key={i} className="claim"><p>{claim.text}</p>
          {claim.citations.map(citation=><button className="citation" key={citation.path+citation.start} onClick={()=>select(citation.path,citation)}>
            <FileIcon path={citation.path}/><code>{citation.path}:{citation.start}–{citation.end}</code><ArrowUpRight size={13}/>
          </button>)}</div>)}
          {answer.limitation&&<p>{answer.limitation}</p>}
          <span className="micro">{answer.model} · {(answer.duration_ms/1000).toFixed(2)} s</span>
        </section>:mode==='question'&&<div className="suggestions">
          <div className="section-label">Starting points</div>
          {suggestions.map((item,i)=><button key={item} onClick={()=>setQuery(overview.id==='parcel-ledger'?item:
            i===0?'Where does the retry route handle invalid attempts?':'Which function determines retry eligibility?')}>
            {overview.id==='parcel-ledger'?item:i===0?'Where does the retry route validate attempts?':'What determines retry eligibility?'}<ArrowUpRight size={14}/>
          </button>)}
        </div>}
        <section className="inspector-context"><div className="section-label">Source context</div>
          <dl><dt>Repository</dt><dd>{overview.id}</dd><dt>Snapshot</dt><dd><code>{short(overview.revision)}</code></dd>
          <dt>Selected file</dt><dd>{source?.path??'—'}</dd><dt>Parser</dt><dd>{source?.parser??'—'}</dd></dl>
        </section>
      </div>
    </aside>
  </section>
}
