import { useState } from 'react';
import storeAPI from '../api/store';

export default function Reconciliation() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const { data: period } = await storeAPI.getReconciliation(year, month);
      setData(period);
    } catch {
      setError('No reconciliation for this period. Generate one first.');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  const generate = async () => {
    setLoading(true);
    const { data: period } = await storeAPI.generateReconciliation(year, month);
    setData(period);
    setLoading(false);
  };

  const explain = async (lineId, explanation) => {
    await storeAPI.explainVariance(lineId, explanation);
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">📊 Month-End Reconciliation</h1>
        <p className="text-slate-500 text-sm">Theoretical (recipe/sold) vs actual consumption — explain variances in-app</p>
      </div>

      <div className="flex flex-wrap gap-3 items-end">
        <div>
          <label className="text-sm block mb-1">Month</label>
          <input type="number" min="1" max="12" value={month} onChange={(e) => setMonth(Number(e.target.value))} className="border rounded-lg px-3 py-2 w-20" />
        </div>
        <div>
          <label className="text-sm block mb-1">Year</label>
          <input type="number" value={year} onChange={(e) => setYear(Number(e.target.value))} className="border rounded-lg px-3 py-2 w-28" />
        </div>
        <button type="button" onClick={load} className="border px-4 py-2 rounded-lg">Load</button>
        <button type="button" onClick={generate} className="bg-blue-600 text-white px-4 py-2 rounded-lg">Generate</button>
      </div>

      {error && <div className="bg-amber-50 text-amber-800 p-4 rounded-xl text-sm">{error}</div>}
      {loading && <p className="text-slate-500">Loading...</p>}

      {data && (
        <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b bg-slate-50">
            <p className="font-semibold">Period: {data.month}/{data.year}</p>
            <p className="text-xs text-slate-500">Generated: {new Date(data.generated_at).toLocaleString()}</p>
          </div>
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-4 py-3 text-left">Product</th>
                <th className="px-4 py-3 text-right">Theoretical</th>
                <th className="px-4 py-3 text-right">Actual</th>
                <th className="px-4 py-3 text-right">Variance</th>
                <th className="px-4 py-3 text-left">Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {data.lines?.filter((l) => Number(l.variance) !== 0 || Number(l.actual_qty) > 0).map((line) => (
                <tr key={line.id} className={Math.abs(Number(line.variance)) > 5 ? 'bg-amber-50/50' : ''}>
                  <td className="px-4 py-3 font-medium">{line.product_name}</td>
                  <td className="px-4 py-3 text-right">{Number(line.theoretical_qty).toFixed(2)}</td>
                  <td className="px-4 py-3 text-right">{Number(line.actual_qty).toFixed(2)}</td>
                  <td className={`px-4 py-3 text-right font-bold ${Number(line.variance) > 0 ? 'text-red-600' : 'text-green-600'}`}>
                    {Number(line.variance) > 0 ? '+' : ''}{Number(line.variance).toFixed(2)}
                  </td>
                  <td className="px-4 py-3">
                    <input
                      type="text"
                      defaultValue={line.explanation}
                      placeholder="Explain variance..."
                      onBlur={(e) => e.target.value !== line.explanation && explain(line.id, e.target.value)}
                      className="w-full border rounded px-2 py-1 text-xs"
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
