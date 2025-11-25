export default function SuggestedTests({ items = [] }) {
  if (!items.length) return null
  return (
    <div className="mt-6 space-y-3">
      {items.map((s) => (
        <div key={s.id} className="bg-white rounded-xl shadow p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-semibold text-slate-800">{s.description}</p>
              <p className="text-xs text-slate-500">Target: {s.target} · Priority: {s.priority}</p>
            </div>
          </div>
          <pre className="mt-3 bg-slate-50 rounded-lg p-3 overflow-x-auto text-xs"><code>{s.test_template}</code></pre>
        </div>
      ))}
    </div>
  )
}
