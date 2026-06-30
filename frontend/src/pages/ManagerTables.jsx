import { useEffect, useState } from 'react';
import ordersAPI from '../api/orders';

export default function ManagerTables() {
  const [tables, setTables] = useState([]);
  const [selected, setSelected] = useState([]);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const { data } = await ordersAPI.getTables();
      console.debug('Tables API response:', data);
      setTables(Array.isArray(data) ? data : []);
      setError('');
    } catch (err) {
      console.error('Failed to load tables', err);
      setError('Unable to load table list. Please try again later.');
      setTables([]);
    }
  };

  useEffect(() => { load(); }, []);

  const toggle = (id) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleMerge = async () => {
    if (selected.length < 2) {
      setMessage('Select at least 2 tables to merge.');
      return;
    }
    const { data } = await ordersAPI.mergeTables(selected);
    setMessage(`Merged tables into Table ${data.merged} (${data.seats} seats total)`);
    setSelected([]);
    load();
  };

  const handleCreate = async () => {
    const name = prompt('Enter table number (numeric):');
    if (!name) return;
    const number = parseInt(name, 10);
    if (Number.isNaN(number)) {
      setMessage('Invalid table number');
      return;
    }
    try {
      const { data } = await ordersAPI.createTable({ number, seats: 4 });
      setMessage(`Created Table ${data.number}`);
      load();
    } catch (err) {
      console.error('Failed to create table', err);
      setMessage('Failed to create table');
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this table? This action cannot be undone.')) return;
    try {
      await ordersAPI.deleteTable(id);
      setMessage('Table deleted');
      load();
    } catch (err) {
      console.error('Failed to delete table', err);
      setMessage('Failed to delete table');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Table Management</h1>
        <p className="text-slate-500 mt-1">Merge tables for large groups — single bill on primary table</p>
      </div>
      {message && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg text-sm">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {tables.length === 0 ? (
          <div className="col-span-full text-slate-500">{error || 'No tables configured yet.'}</div>
        ) : (
          <>
            {tables.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => toggle(t.id)}
                className={`p-4 rounded-xl border-2 text-left transition ${
                  selected.includes(t.id) ? 'border-blue-600 bg-blue-50' : 'border-slate-200 bg-white'
                }`}
              >
                <p className="font-bold">Table {t.number}</p>
                <p className="text-sm text-slate-500">{t.seats} seats</p>
                <p className={`text-xs mt-1 font-medium ${t.status === 'free' ? 'text-green-600' : 'text-red-600'}`}>
                  {t.status === 'free' ? '🟢 FREE' : '🔴 BUSY'}
                </p>
              </button>
            ))}
          </>
        )}
      </div>
      <button
        type="button"
        onClick={handleMerge}
        disabled={selected.length < 2}
        className="px-6 py-3 bg-blue-600 text-white rounded-lg font-medium disabled:opacity-50"
      >
        🔗 Merge Selected Tables ({selected.length})
      </button>
    </div>
  );
}
