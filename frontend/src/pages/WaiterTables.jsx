import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ordersAPI from '../api/orders';

function formatRupee(n) {
  return `₹${Number(n).toFixed(0)}`;
}

export default function WaiterTables() {
  const [tables, setTables] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const { data } = await ordersAPI.getTables();
      console.debug('getTables response:', data);
      setTables(Array.isArray(data) ? data : data?.results ?? []);
      setError('');
    } catch (err) {
      console.error('WaiterTables failed to load tables', err);
      setError('Unable to load tables. Please refresh or contact support.');
      setTables([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  const handleRepeat = async (tableId) => {
    try {
      const { data: last } = await ordersAPI.repeatLast(tableId);
      const items = last.items.map((i) => ({ menu_item_id: i.menu_item_id, quantity: i.quantity }));
      await ordersAPI.createOrder({ table_id: tableId, covers: last.covers, notes: '', items });
      load();
    } catch {
      alert('No previous order today for this table.');
    }
  };

  if (loading) return <div className="text-slate-500">Loading tables...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Restaurant Tables</h1>
        <p className="text-slate-500 mt-1">Select a table to place or view orders</p>
      </div>
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      {tables.length === 0 ? (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-slate-600">
          No tables found. Please refresh the page or check that the backend tables endpoint is available.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {tables.map((t) => {
          const busy = t.status === 'occupied';
          return (
            <div
              key={t.id}
              className={`rounded-xl border-2 p-5 shadow-sm bg-white ${
                busy ? 'border-red-300' : 'border-green-300'
              }`}
            >
              <div className="flex justify-between items-start">
                <h2 className="text-lg font-bold">Table {t.number}</h2>
                <span className={`text-sm font-semibold ${busy ? 'text-red-600' : 'text-green-600'}`}>
                  {busy ? '🔴 BUSY' : '🟢 FREE'}
                </span>
              </div>
              <p className="text-slate-500 text-sm mt-1">{t.seats} seats</p>
              {busy && t.active_order_status && (
                <p className="text-xs text-amber-600 mt-2 uppercase font-medium">{t.active_order_status}</p>
              )}
              <div className="mt-4 flex flex-col gap-2">
                {busy && t.active_order_id ? (
                  <Link
                    to={`/waiter/order/${t.id}?order=${t.active_order_id}`}
                    className="text-center py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700"
                  >
                    View Order
                  </Link>
                ) : (
                  <Link
                    to={`/waiter/order/${t.id}`}
                    className="text-center py-2 rounded-lg bg-green-600 text-white text-sm font-medium hover:bg-green-700"
                  >
                    New Order
                  </Link>
                )}
                <button
                  type="button"
                  onClick={() => handleRepeat(t.id)}
                  className="py-2 rounded-lg border border-slate-200 text-sm text-slate-600 hover:bg-slate-50"
                >
                  🔄 Repeat Last Order
                </button>
              </div>
            </div>
          );
        })}
        </div>
      )}
    </div>
  );
}
