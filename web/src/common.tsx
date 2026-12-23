import { useState, type ReactNode } from 'react'
import { FileCode2, FileText, Database, AlertCircle } from 'lucide-react'

export function FileIcon({path}: {path:string}) {
  if (path.endsWith('.sql')) return <Database size={15} className="file-sql" />
  if (path.endsWith('.md')) return <FileText size={15} className="file-md" />
  if (path.endsWith('.py')) return <FileCode2 size={15} className="file-python" />
  return <FileCode2 size={15} className="file-ts" />
}

const pattern = /("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|#[^\n]*|\/\/[^\n]*|\b(?:from|import|class|def|return|raise|if|else|except|try|export|type|interface|function|const|let|new|private|readonly|for|in|async|await|None|True|False|ALTER|TABLE|ADD|COLUMN|CREATE|SELECT|INDEX|WHERE|UPDATE|INSERT)\b|\b\d+\b|\b[A-Za-z_]\w*(?=\())/g
function highlight(line:string):ReactNode[] {
  return line.split(pattern).map((part, i)=>{
    if (i % 2 === 0) return part
    const kind = /^["']/.test(part) ? 'string' : /^(#|\/\/)/.test(part) ? 'comment' :
      /^\d/.test(part) ? 'number' : /^\w+$/.test(part) && line.includes(part+'(') ? 'call' : 'keyword'
    return <span className={'syntax-'+kind} key={i}>{part}</span>
  })
}

export function Code({text, selected, onLine, diff=false}: {text:string;selected?:[number,number];onLine?:(line:number)=>void;diff?:boolean}) {
  const lines=text.replace(/\n$/, '').split('\n')
  let before=0,after=0
  return <div className="code" aria-label={diff?'Unified diff':'Source code'} tabIndex={0}>
    {lines.map((line,i)=>{
      const head = diff && /^(--- |\+\+\+ |@@)/.test(line)
      const kind = diff && !head ? line[0] : ''
      if (head && line.startsWith('@@')) {
        const counts=line.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)/)
        if (counts) {before=Number(counts[1]);after=Number(counts[2])}
      }
      const old = diff && !head && kind !== '+' ? before++ : ''
      const next = diff && !head && kind !== '-' ? after++ : ''
      return <div id={diff?undefined:'line-'+(i+1)} key={i} className={
        'code-line '+(head?'hunk':kind==='+'?'added':kind==='-'?'removed':
          selected&&i+1>=selected[0]&&i+1<=selected[1]?'selected':'')}>
        {diff?<><span className="line-number">{old}</span><span className="line-number">{next}</span></>:
          onLine?<button aria-label={'Select line '+(i+1)} className="line-number" onClick={()=>onLine(i+1)}>{i+1}</button>:
          <span className="line-number">{i+1}</span>}
        <code>{head?line:highlight(line)}{line===''?' ':''}</code>
      </div>
    })}
  </div>
}

export function Message({text}: {text:string}) {
  return text ? <p role="alert" className="message"><AlertCircle size={16}/>{text}</p> : null
}
export function Blank({title,children}: {title:string;children?:ReactNode}) {
  return <div className="blank"><strong>{title}</strong>{children&&<div>{children}</div>}</div>
}
export function useJob() {
  const [busy,setBusy]=useState('')
  const [error,setError]=useState('')
  async function run<T>(label:string, action:()=>Promise<T>) {
    setBusy(label);setError('')
    try { return await action() }
    catch (reason) { setError(reason instanceof Error?reason.message:'Request failed');return undefined }
    finally { setBusy('') }
  }
  return {busy,error,run}
}
export function date(value:string){return new Date(value).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})}
