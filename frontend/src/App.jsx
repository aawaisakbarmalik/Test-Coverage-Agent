import { useEffect, useRef, useState } from 'react'
import { ingest, getTask } from './api'
import CoverageTable from './components/CoverageTable'
import SuggestedTests from './components/SuggestedTests'

const DEFAULT_PAYLOAD = {
  language: 'python',
  input_type: 'files', // 'git' | 'zip' | 'files'
  url_or_path: '',
  branch: 'main',
}

export default function App() {
  const [payload, setPayload] = useState(DEFAULT_PAYLOAD)
  const [assignment, setAssignment] = useState(null)
  const [task, setTask] = useState(null)
  const [loading, setLoading] = useState(false)
  const pollRef = useRef(null)

  const startIngest = async (e) => {
    e.preventDefault()
    setLoading(true)
    setTask(null)
    try {
      const res = await ingest(payload)
      setAssignment(res)
      const id = res?.task?.task_id
      if (!id) throw new Error('No task_id returned')
      pollRef.current && clearInterval(pollRef.current)
      pollRef.current = setInterval(async () => {
        try {
          const t = await getTask(id)
          setTask(t)
          if (t?.status === 'finished' || t?.status === 'failed') {
            clearInterval(pollRef.current)
            pollRef.current = null
          }
        } catch {
          clearInterval(pollRef.current)
          pollRef.current = null
        }
      }, 1000)
    } catch (err) {
      alert(err.message || 'Failed to start task')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => () => pollRef.current && clearInterval(pollRef.current), [])

  const result = task?.result
  const summary = result?.results?.summary
  const files = result?.results?.coverage_by_file || []
  const suggestions = result?.results?.suggested_tests || []

  return (
    <div className="min-h-screen p-6">
      <div className="max-w-5xl mx-auto">
        <header className="flex items-center gap-4">
          <img src="/mock.png" alt="mock" className="h-12 w-12 rounded-xl shadow" onError={(e)=>{e.currentTarget.style.display='none'}}/>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Test Coverage Agent</h1>
            <p className="text-slate-600">Ensures critical paths are tested and proposes new tests.</p>
          </div>
        </header>

        <form onSubmit={startIngest} className="mt-6 bg-white rounded-2xl shadow p-5 grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="col-span-1">
            <label className="block text-xs font-semibold text-slate-600">Language</label>
            <select className="mt-1 w-full border rounded-lg p-2" value={payload.language} onChange={(e)=>setPayload(p=>({...p, language:e.target.value}))}>
              <option value="python">Python</option>
              <option value="javascript">JavaScript</option>
              <option value="java">Java</option>
            </select>
          </div>

          <div className="col-span-1">
            <label className="block text-xs font-semibold text-slate-600">Input Type</label>
            <select className="mt-1 w-full border rounded-lg p-2" value={payload.input_type} onChange={(e)=>setPayload(p=>({...p, input_type:e.target.value}))}>
              <option value="files">Local Path</option>
              <option value="git">Git URL</option>
              <option value="zip">Zip Path</option>
            </select>
          </div>

          <div className="col-span-2">
            <label className="block text-xs font-semibold text-slate-600">URL or Path</label>
            <input className="mt-1 w-full border rounded-lg p-2 font-mono" placeholder="C:\\path\\to\\repo or https://..." value={payload.url_or_path} onChange={(e)=>setPayload(p=>({...p, url_or_path:e.target.value}))} />
          </div>

          <div className="col-span-1">
            <label className="block text-xs font-semibold text-slate-600">Branch (git only)</label>
            <input className="mt-1 w-full border rounded-lg p-2" value={payload.branch} onChange={(e)=>setPayload(p=>({...p, branch:e.target.value}))} />
          </div>

          <div className="col-span-3 flex items-end gap-3">
            <button type="submit" disabled={loading} className="inline-flex items-center px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold shadow hover:bg-indigo-700 disabled:opacity-50">
              {loading ? 'Starting…' : 'Start Analysis'}
            </button>
            {assignment && (
              <span className="text-xs text-slate-500">task_id: <code className="font-mono">{assignment?.task?.task_id}</code></span>
            )}
          </div>
        </form>

        {task && (
          <section className="mt-6">
            <div className="bg-white rounded-2xl shadow p-5">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">Task Status: <span className="font-mono">{task.status}</span></h2>
                  {summary && (
                    <p className="text-sm text-slate-600 mt-1">Overall Coverage: {summary.overall_coverage != null ? (summary.overall_coverage * 100).toFixed(1) + '%' : '—'} · Files: {summary.total_files}</p>
                  )}
                </div>
                {result?.errors && <span className="text-sm text-rose-600">{String(result.errors)}</span>}
              </div>

              <CoverageTable files={files} />
              <SuggestedTests items={suggestions} />

              {result?.results?.artifacts?.length ? (
                <div className="mt-6 text-sm text-slate-600">
                  <p>Artifact: <code className="font-mono">{result.results.artifacts[0].path}</code></p>
                </div>
              ) : null}
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
