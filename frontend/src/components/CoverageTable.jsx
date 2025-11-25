export default function CoverageTable({ files = [] }) {
  if (!files.length) return null
  return (
    <div className="mt-6 overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200 bg-white shadow rounded-xl">
        <thead className="bg-slate-50">
          <tr>
            <th className="px-4 py-3 text-left text-sm font-semibold text-slate-700">File</th>
            <th className="px-4 py-3 text-left text-sm font-semibold text-slate-700">Coverage</th>
            <th className="px-4 py-3 text-left text-sm font-semibold text-slate-700">Missing Lines</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {files.map((f, i) => (
            <tr key={i}>
              <td className="px-4 py-2 font-mono text-sm text-slate-800">{f.path}</td>
              <td className="px-4 py-2 text-sm">{(f.coverage * 100).toFixed(1)}%</td>
              <td className="px-4 py-2 text-sm">{f.missing_lines?.length ? f.missing_lines.join(', ') : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
