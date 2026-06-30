import { useEffect, useState } from 'react';
import { stockAPI } from '../api/index';
import OfflineBanner from '../components/OfflineBanner';

function Badge({ label, days, par, balance }) {
  if (!label) return <span className="text-sm text-slate-500">—</span>;
  let color = 'bg-green-100 text-green-800';
  if (label.includes('Critical') || (par && Number(balance) <= Number(par))) color = 'bg-red-100 text-red-800';
  else if (label.includes('Runs out in') && Number(days) <= 3) color = 'bg-amber-100 text-amber-800';
  return <span className={`${color} px-3 py-1 rounded-full text-sm font-medium`}>{label}</span>;
}

export default function StoreStock() {
  const [balances, setBalances] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    stockAPI.balances().then(({ data }) => {
      if (mounted) setBalances(Array.isArray(data) ? data : data.results || []);
    }).finally(() => setLoading(false));
    return () => { mounted = false; };
  }, []);

  return (
    <div className="max-w-3xl mx-auto">
      <OfflineBanner />
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Store Stock Levels</h1>
        <p className="text-sm text-slate-500">Updated: live</p>
      </div>

      <div className="bg-white rounded-xl border">
        <table className="min-w-full text-left">
          <thead className="bg-slate-50 text-slate-600 text-sm">
            <tr>
              <th className="p-3">Ingredient</th>
              <th className="p-3">Balance</th>
              <th className="p-3">Par</th>
              <th className="p-3">Days Remaining</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={4} className="p-4 text-center text-slate-500">Loading…</td></tr>
            )}
            {!loading && balances.map((b) => (
              <tr key={`${b.property}-${b.ingredient.id}`} className="border-t">
                <td className="p-3">
                  <div className="font-medium">{b.ingredient.name}</div>
                  <div className="text-xs text-slate-500">{b.ingredient.base_unit_name}</div>
                </td>
                <td className="p-3">{b.balance_in_base_unit}</td>
                <td className="p-3">{b.ingredient.par_level || '—'}</td>
                <td className="p-3"><Badge label={b.label} days={b.days_remaining} par={b.ingredient.par_level} balance={b.balance_in_base_unit} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
