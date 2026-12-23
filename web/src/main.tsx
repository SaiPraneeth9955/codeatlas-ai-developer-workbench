import { createRoot } from 'react-dom/client'
import { useEffect, useRef, useState } from 'react'
import { Activity, BookOpen, Boxes, CircleDot, Command, Database, GitBranch, GitPullRequest, ScanLine, Search, X } from 'lucide-react'
import { api, repoPath, short, type Citation, type Overview, type Repository } from './api'
import { Explore } from './explore'
import { Changes } from './changes'
import { Prompts, Migrations, Velocity } from './studios'
import { Blank, FileIcon, Message } from './common'
import './styles.css'

const NAV = [
  ['Explore',ScanLine],['Changes',GitPullRequest],['Prompts',BookOpen],['Migrations',Database],['Velocity',Activity],
] as const
type View = (typeof NAV)[number][0]
function route():View { return NAV.find(([name])=>name.toLowerCase()===location.hash.slice(1))?.[0]??'Explore' }

function App() {
  const [repositories,setRepositories]=useState<Repository[]>([])
  const [repo,setRepo]=useState('parcel-ledger')
  const [overview,setOverview]=useState<Overview|null>(null)
  const [view,setView]=useState<View>(route)
  const [tabs,setTabs]=useState<string[]>([])
  const [file,setFile]=useState('')
  const [citation,setCitation]=useState<Citation|null>(null)
  const [error,setError]=useState('')
  const [query,setQuery]=useState('')
  const [paletteIndex,setPaletteIndex]=useState(0)
  const dialog=useRef<HTMLDialogElement>(null)
  const entry=useRef<HTMLInputElement>(null)
  const paletteButton=useRef<HTMLButtonElement>(null)

  useEffect(()=>{api<Repository[]>('/repositories').then(setRepositories).catch(err=>setError(err.message))},[])
  useEffect(()=>{
    let active=true
    setError('');setOverview(null);setTabs([]);setFile('');setCitation(null)
    api<Overview>(repoPath(repo)).then(data=>{
      if(!active) return
      const target=data.files.find(item=>item.path===(repo==='parcel-ledger'?'app/rules.py':'src/retry.ts'))?.path??data.files[0]?.path??''
      const secondary=data.files.find(item=>item.path===(repo==='parcel-ledger'?'app/main.py':'src/queue.ts'))?.path
      setOverview(data);setTabs(target?(secondary&&secondary!==target?[target,secondary]:[target]):[]);setFile(target)
    }).catch(err=>{if(active)setError(err.message)})
    return ()=>{active=false}
  },[repo])
  useEffect(()=>{
    function change(){setView(route())}
    function key(event:globalThis.KeyboardEvent) {
      if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){
        event.preventDefault()
        if(dialog.current?.open) dialog.current.close();else openPalette()
      }
    }
    window.addEventListener('hashchange',change);window.addEventListener('keydown',key)
    return ()=>{window.removeEventListener('hashchange',change);window.removeEventListener('keydown',key)}
  },[])

  function openPalette(){setQuery('');setPaletteIndex(0);dialog.current?.showModal();entry.current?.focus()}
  function navigate(next:View){setView(next);location.hash=next.toLowerCase()}
  function open(path:string,nextCitation?:Citation){
    setFile(path);setCitation(nextCitation??null);setTabs(prev=>prev.includes(path)?prev:[...prev,path])
  }
  function locate(next:Citation){open(next.path,next);navigate('Explore')}
  function close(path:string){
    const others=tabs.filter(item=>item!==path);setTabs(others)
    if(file===path){setFile(others.at(-1)??'');setCitation(null)}
  }
  const entries=overview?.files.flatMap(item=>[
    {path:item.path,name:item.path,citation:undefined},
    ...item.symbols.map(symbol=>({path:item.path,name:symbol.name,citation:{
      path:item.path,start:symbol.start,end:symbol.end,symbol:symbol.name,revision:overview.revision,
    }})),
  ]).filter(item=>(item.path+' '+item.name).toLowerCase().includes(query.toLowerCase())).slice(0,15)??[]
  function choose(index:number){const item=entries[index];if(item){open(item.path,item.citation);navigate('Explore');dialog.current?.close()}}
  return <div className="app">
    <a className="skip" href="#workspace">Skip to workspace</a>
    <header className="topbar">
      <a className="brand" href="#explore" aria-label="CodeAtlas Explore" onClick={()=>navigate('Explore')}>
        <span className="brand-mark"><Boxes size={19}/></span><strong>CodeAtlas</strong>
      </a>
      <div className="repo-select"><GitBranch size={14}/><select aria-label="Active repository" value={repo} onChange={event=>setRepo(event.target.value)}>
        {(repositories.length?repositories:[{id:'parcel-ledger'}]).map(r=><option key={r.id}>{r.id}</option>)}
      </select></div>
      <span className="revision"><CircleDot size={12}/><code>{overview?short(overview.revision):'…'}</code></span>
      <nav aria-label="Workspaces">{NAV.map(([name,Icon])=><a href={'#'+name.toLowerCase()} key={name}
        aria-current={view===name?'page':undefined} onClick={()=>navigate(name)}><Icon size={15}/>{name}</a>)}</nav>
      <button type="button" className="palette-trigger" aria-haspopup="dialog" ref={paletteButton} onClick={openPalette}>
        <Search size={15}/><span>Find file or symbol</span><kbd><Command size={11}/> K</kbd>
      </button>
    </header>
    <main id="workspace" tabIndex={-1}>
      {error?<Message text={error}/>:!overview?<Blank title="Loading repository snapshot"/>:
      view==='Explore'?<Explore key={repo} overview={overview} path={file} activeCitation={citation} editorTabs={tabs} open={open} onClose={close}/>:
      view==='Changes'?<Changes key={repo} overview={overview} locate={locate}/>:
      view==='Prompts'?<Prompts repository={repo} locate={locate}/>:
      view==='Migrations'?<Migrations/>:<Velocity/>}
    </main>
    <footer className="statusbar"><span><i/> Local workspace</span>
      <span><GitBranch size={12}/> {repo}</span><span>Snapshot {overview?short(overview.revision):'—'}</span>
      <span className="status-end">{overview?.files.length??0} indexed files · {overview?.files.reduce((total,f)=>total+f.symbols.length,0)??0} symbols</span>
    </footer>
    <dialog ref={dialog} className="palette" aria-label="Open a file or symbol" onClose={()=>paletteButton.current?.focus()}
      onKeyDown={event=>{
        if(event.key==='ArrowDown'||event.key==='ArrowUp'){
          event.preventDefault();setPaletteIndex(i=>Math.max(0,Math.min(entries.length-1,i+(event.key==='ArrowDown'?1:-1))))
        }
        if(event.key==='Enter'&&event.target===entry.current){event.preventDefault();choose(paletteIndex)}
      }}>
      <div className="palette-input"><Search size={18}/><input aria-label="Search files and symbols" ref={entry} value={query}
        onChange={event=>{setQuery(event.target.value);setPaletteIndex(0)}} placeholder="Type a file path or symbol…"/>
        <button aria-label="Close command palette" onClick={()=>dialog.current?.close()}><X size={16}/></button>
      </div>
      <div className="palette-results">{entries.map((item,i)=><button className={paletteIndex===i?'chosen':''}
        key={item.path+'-'+item.name+'-'+i} onClick={()=>choose(i)}><FileIcon path={item.path}/>
        <span>{item.name}</span>{item.citation&&<code>{item.path}:{item.citation.start}</code>}
      </button>)}{entries.length===0&&<p className="muted">No matching files or symbols.</p>}</div>
    </dialog>
  </div>
}
createRoot(document.getElementById('root')!).render(<App/>)
