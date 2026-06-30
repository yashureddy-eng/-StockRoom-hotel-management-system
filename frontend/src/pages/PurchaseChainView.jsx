import { useEffect, useMemo, useState } from 'react';
import { stockAPI } from '../api/index';

function formatValue(value) {
  return value == null || value === '' ? '—' : value;
}

export default function PurchaseChainView() {
  const [balances, setBalances] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    stockAPI.balances().then(({ data }) => {
      if (!active) return;
      const list = Array.isArray(data) ? data : data.results || [];
      setBalances(list);
    }).catch((err) => {
      console.error(err);
      if (active) setBalances([]);
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const filteredBalances = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return balances;
    return balances.filter((item) => item?.ingredient?.name?.toLowerCase().includes(term));
  }, [balances, query]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Chain Stock View</h1>
        <p className="text-slate-500 mt-1">All property ingredient balances and par comparison for admin review.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-3xl border border-slate-200 bg-white p-4 shadow-sm">
          <label className="text-sm font-medium text-slate-700">Search ingredient</label>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by ingredient name"
            className="mt-3 w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm"
          />
        </div>
      </div>

      <div className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full text-left text-sm text-slate-700">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3">Property</th>
              <th className="px-4 py-3">Ingredient</th>
              <th className="px-4 py-3">Balance</th>
              <th className="px-4 py-3">Par Level</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {loading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">Loading…</td>
              </tr>
            ) : filteredBalances.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">No balances match your search.</td>
              </tr>
            ) : (
              filteredBalances.map((item) => {
                const propertyName = item?.property?.name || item?.property || 'Unknown';
                const ingredientName = item?.ingredient?.name || 'Unknown ingredient';
                const balance = item?.balance_in_base_unit ?? item?.balance ?? '—';
                const parLevel = item?.ingredient?.par_level ?? '—';
                const low = Number(balance) <= Number(parLevel);
                return (
                  <tr key={`${propertyName}-${ingredientName}-${item?.ingredient?.id ?? Math.random()}`} className="hover:bg-slate-50">
                    <td className="px-4 py-4 align-top text-slate-700">{propertyName}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{ingredientName}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{formatValue(balance)}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{formatValue(parLevel)}</td>
                    <td className="px-4 py-4 align-top">
                      <span className={`inline-flex rounded-full px-3 py-1 text-sm font-semibold ${low ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                        {low ? 'Low' : 'OK'}
                      </span>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
