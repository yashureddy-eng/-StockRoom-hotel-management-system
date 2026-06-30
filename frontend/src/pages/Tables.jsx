import { useEffect, useState } from 'react';
import ordersAPI from '../api/orders';

export default function Tables() {
  const [tables, setTables] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    ordersAPI.getTables()
      .then(({ data }) => {
        console.debug('Tables list:', data);
        setTables(data);
      })
      .catch((err) => {
        console.error('Failed to load tables', err);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-slate-500">Loading tables...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Tables</h1>
        <p className="text-slate-500 mt-1">Manage restaurant tables</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {tables.length === 0 ? (
          <p className="text-slate-400 col-span-full">No tables configured yet.</p>
        ) : (
          tables.map((t) => (
            <div key={t.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex justify-between items-start">
                <div>
                  <h2 className="text-lg font-semibold">Table {t.number}</h2>
                  <p className="text-sm text-slate-500">{t.seats} seats · {t.status}</p>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
