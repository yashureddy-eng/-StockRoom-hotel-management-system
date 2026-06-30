import { useEffect, useState } from 'react';
import ordersAPI from '../api/orders';
import storeAPI from '../api/store';

const emptyBatchRow = () => ({ menu_item_id: '', quantity: 1 });

function formatStockError(err) {
  const data = err.response?.data;
  if (data?.shortages?.length) {
    return data.shortages.map((s) =>
      `${s.menu_item ? s.menu_item + ': ' : ''}${s.ingredient} — need ${s.needed} ${s.unit}, have ${s.available}`
    ).join('; ');
  }
  return data?.detail || data?.[0] || 'Insufficient stock';
}

export default function ChefRecipes() {
  const [menu, setMenu] = useState([]);
  const [logs, setLogs] = useState([]);
  const [batchRows, setBatchRows] = useState([emptyBatchRow(), emptyBatchRow(), emptyBatchRow()]);
  const [selected, setSelected] = useState('');
  const [qty, setQty] = useState(1);
  const [posRef, setPosRef] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    const [{ data: menuData }, { data: logData }] = await Promise.all([
      ordersAPI.getMenu(),
      storeAPI.listRecipeLogs(),
    ]);
    const items = [];
    const collect = (arr) => arr?.forEach((i) => items.push(i));
    Object.values(menuData.veg || {}).forEach(collect);
    Object.values(menuData.non_veg || {}).forEach(collect);
    Object.values(menuData.beverages || {}).forEach(collect);
    collect(menuData.todays_special);
    collect(menuData.kids_menu);
    setMenu(items);
    setLogs(logData);
  };

  useEffect(() => { load(); }, []);

  const batchSubmit = async () => {
    setError('');
    setMessage('');
    const items = batchRows
      .filter((r) => r.menu_item_id)
      .map((r) => ({ menu_item_id: Number(r.menu_item_id), quantity: Number(r.quantity) || 1 }));
    if (!items.length) {
      setError('Add at least one dish.');
      return;
    }
    try {
      const { data } = await storeAPI.batchRecipeConsume(items);
      setMessage(`End of service: ${data.count} dish type(s) logged — stock deducted in one batch.`);
      setBatchRows([emptyBatchRow(), emptyBatchRow(), emptyBatchRow()]);
      load();
    } catch (err) {
      setError(formatStockError(err));
    }
  };

  const posSimulate = async () => {
    setError('');
    try {
      const { data } = await storeAPI.posDishPrepared({
        menu_item_id: Number(selected),
        quantity: qty,
        order_ref: posRef || `POS-${Date.now()}`,
      });
      setMessage(data.message);
      load();
    } catch (err) {
      setError(formatStockError(err));
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold">🍳 Recipe Consumption</h1>
        <p className="text-slate-500 text-sm">Manual end-of-service logging or automatic POS events</p>
      </div>

      {message && <div className="bg-green-50 text-green-700 p-4 rounded-xl text-sm">{message}</div>}
      {error && <div className="bg-red-50 text-red-700 p-4 rounded-xl text-sm">{error}</div>}

      <div className="bg-white border rounded-xl p-5 space-y-4">
        <h2 className="font-semibold">📝 End of Service — Batch Log</h2>
        <p className="text-xs text-slate-500">No POS linked? Select dishes prepared today and deduct all ingredients in one batch.</p>
        {batchRows.map((row, idx) => (
          <div key={idx} className="flex gap-2">
            <select
              value={row.menu_item_id}
              onChange={(e) => {
                const next = [...batchRows];
                next[idx].menu_item_id = e.target.value;
                setBatchRows(next);
              }}
              className="flex-1 border rounded-lg px-3 py-2 text-sm"
            >
              <option value="">Select dish...</option>
              {menu.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
            <input
              type="number"
              min="1"
              value={row.quantity}
              onChange={(e) => {
                const next = [...batchRows];
                next[idx].quantity = e.target.value;
                setBatchRows(next);
              }}
              className="w-20 border rounded-lg px-2 py-2 text-sm"
              placeholder="Qty"
            />
          </div>
        ))}
        <div className="flex gap-2">
          <button type="button" onClick={() => setBatchRows([...batchRows, emptyBatchRow()])} className="text-sm text-blue-600">+ Add row</button>
          <button type="button" onClick={batchSubmit} className="ml-auto bg-amber-500 text-white px-5 py-2 rounded-lg font-medium">
            Deduct All in Batch
          </button>
        </div>
      </div>

      <div className="bg-purple-50 border border-purple-200 rounded-xl p-5 space-y-4">
        <h2 className="font-semibold">🖥️ POS Integration (Automatic)</h2>
        <p className="text-xs text-slate-600">
          External POS sends POST to <code className="bg-white px-1 rounded">/api/store/pos/webhook/</code> with header{' '}
          <code className="bg-white px-1 rounded">X-POS-Key: mock-pos-key</code>
        </p>
        <select value={selected} onChange={(e) => setSelected(e.target.value)} className="w-full border rounded-xl px-4 py-3">
          <option value="">Simulate dish prepared...</option>
          {menu.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
        </select>
        <div className="flex gap-2">
          <input type="number" min="1" value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-24 border rounded-lg px-3 py-2" />
          <input type="text" placeholder="POS order ref" value={posRef} onChange={(e) => setPosRef(e.target.value)} className="flex-1 border rounded-lg px-3 py-2 text-sm" />
          <button type="button" onClick={posSimulate} disabled={!selected} className="bg-purple-600 text-white px-4 py-2 rounded-lg disabled:opacity-50">
            Simulate POS Event
          </button>
        </div>
      </div>

      <div className="bg-slate-50 border rounded-xl p-5">
        <h2 className="font-semibold mb-3">Recent Consumption (traceable in Stock Movements as RECIPE)</h2>
        {logs.length === 0 ? <p className="text-slate-500 text-sm">No logs yet.</p> : (
          <ul className="space-y-2 text-sm">
            {logs.map((l) => (
              <li key={l.id} className="flex justify-between bg-white p-3 rounded-lg">
                <span>{l.menu_item} x{l.quantity}</span>
                <span className="text-slate-500">{l.source} {l.order_ref && `(${l.order_ref})`}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
