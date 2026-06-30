import { useEffect, useState } from 'react';
import storeAPI from '../api/store';

export default function StoreAlerts() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    const { data } = await storeAPI.getAlerts();
    setAlerts(data);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const acknowledge = async (id) => {
    await storeAPI.acknowledgeAlert(id);
    load();
  };

  const roleGuide = {
    breached: { who: 'Store Keeper + F&B Manager', action: 'Raise purchase request or receive delivery immediately' },
    approaching: { who: 'Chef + F&B Manager', action: 'Plan purchase before par is breached' },
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold">⚠️ Par Level Alerts</h1>
        <p className="text-slate-500 text-sm">Context-aware stock warnings with usage projections</p>
      </div>

      {loading ? (
        <p className="text-slate-500">Loading alerts...</p>
      ) : alerts.length === 0 ? (
        <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-green-800">All ingredients above par level. ✅</div>
      ) : (
        alerts.map((a) => (
          <div key={a.id} className={`rounded-xl border p-5 ${a.alert_level === 'breached' ? 'bg-red-50 border-red-300' : 'bg-amber-50 border-amber-300'}`}>
            <div className="flex justify-between items-start gap-4">
              <div>
                <p className="font-bold text-lg">{a.product_name}</p>
                <span className={`text-xs font-bold uppercase px-2 py-0.5 rounded ${a.alert_level === 'breached' ? 'bg-red-200 text-red-800' : 'bg-amber-200 text-amber-800'}`}>
                  {a.alert_level}
                </span>
                <p className="mt-2 text-sm">{a.message}</p>
                <div className="mt-3 text-xs space-y-1 text-slate-600">
                  <p><strong>Notify:</strong> {a.notify_roles}</p>
                  <p><strong>Action:</strong> {a.action_required}</p>
                  <p><strong>Who acts:</strong> {roleGuide[a.alert_level]?.who}</p>
                </div>
              </div>
              <button type="button" onClick={() => acknowledge(a.id)} className="shrink-0 bg-white border px-4 py-2 rounded-lg text-sm font-medium hover:bg-slate-50">
                ✓ Acknowledge
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
