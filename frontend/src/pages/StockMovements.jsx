import { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { productsAPI, stockAPI } from '../api/index';
import Modal from '../components/Modal';

const MOVEMENT_TYPES = [
  { value: 'IN', label: 'Stock In', color: 'text-green-600' },
  { value: 'OUT', label: 'Stock Out', color: 'text-blue-600' },
  { value: 'KITCHEN_ISSUE', label: 'Kitchen Issue', color: 'text-indigo-600' },
  { value: 'RECIPE', label: 'Recipe Consumption', color: 'text-purple-600' },
  { value: 'DEFECT', label: 'Defect', color: 'text-amber-600' },
  { value: 'WASTE', label: 'Waste', color: 'text-red-600' },
  { value: 'SPOILAGE', label: 'Spoilage', color: 'text-orange-600' },
  { value: 'ADJUST', label: 'Adjustment', color: 'text-purple-600' },
  { value: 'RETURN', label: 'Return to Vendor', color: 'text-orange-600' },
];

const TYPE_COLORS = Object.fromEntries(MOVEMENT_TYPES.map((t) => [t.value, t.color]));

const emptyForm = () => ({
  product: '',
  movement_type: 'OUT',
  quantity: '',
  reason: '',
  reference_no: '',
});

export default function StockMovements() {
  const { isAdmin, isManager, isStaff, role } = useAuth();
  const canIN = isAdmin || isManager;
  const [movements, setMovements] = useState([]);
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState(emptyForm());
  const [filterType, setFilterType] = useState('');
  const [filterProduct, setFilterProduct] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [chapliOpen, setChapliOpen] = useState(false);
  const [bulkRows, setBulkRows] = useState([{ product: '', quantity: '', reason: 'Bulk stock IN' }]);

  const allowedTypes = canIN
    ? MOVEMENT_TYPES
    : MOVEMENT_TYPES.filter((t) => ['OUT', 'DEFECT', 'WASTE', 'SPOILAGE', 'RETURN', 'KITCHEN_ISSUE'].includes(t.value));

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterType) params.movement_type = filterType;
      if (filterProduct) params.product = filterProduct;
      if (search) params.search = search;
      const [movRes, prodRes] = await Promise.all([
        stockAPI.movements(params),
        productsAPI.list(),
      ]);
      setMovements(Array.isArray(movRes.data) ? movRes.data : movRes.data.results || []);
      setProducts(Array.isArray(prodRes.data) ? prodRes.data : prodRes.data.results || []);
    } finally {
      setLoading(false);
    }
  }, [filterType, filterProduct, search]);

  useEffect(() => {
    const t = setTimeout(load, 300);
    return () => clearTimeout(t);
  }, [load]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await stockAPI.createMovement({
        product: Number(form.product),
        movement_type: form.movement_type,
        quantity: Number(form.quantity),
        reason: form.reason,
        reference_no: form.reference_no,
      });
      setSuccess('Movement recorded. Stock updated automatically.');
      setForm(emptyForm());
      load();
    } catch (err) {
      setError(err.response?.data?.movement_type?.[0] || err.response?.data?.detail || err.response?.data?.non_field_errors?.[0] || 'Failed to record movement.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleChapliSubmit = async () => {
    setSubmitting(true);
    setError('');
    try {
      for (const row of bulkRows) {
        if (!row.product || !row.quantity) continue;
        await stockAPI.createMovement({
          product: Number(row.product),
          movement_type: 'IN',
          quantity: Number(row.quantity),
          reason: row.reason || 'Chapli bulk stock IN',
          reference_no: 'CHAPLI-BULK',
        });
      }
      setSuccess('Chapli bulk entry complete — all items stocked IN.');
      setChapliOpen(false);
      setBulkRows([{ product: '', quantity: '', reason: 'Bulk stock IN' }]);
      load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Bulk entry failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Stock Movements</h1>
          <p className="text-slate-500 mt-1">Record movements — stock auto-updates on save</p>
        </div>
        {canIN && (
          <button type="button" onClick={() => setChapliOpen(true)} className="bg-amber-500 hover:bg-amber-600 text-white font-semibold px-5 py-2.5 rounded-lg">
            🍞 Chapli — Bulk Stock IN
          </button>
        )}
      </div>

      {success && <div className="bg-green-50 text-green-700 px-4 py-3 rounded-lg text-sm">{success}</div>}
      {error && <div className="bg-red-50 text-red-700 px-4 py-3 rounded-lg text-sm">{error}</div>}

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <h2 className="md:col-span-2 lg:col-span-3 text-lg font-semibold text-slate-900">Record Movement</h2>
        <div>
          <label className="block text-sm font-medium mb-1">Product *</label>
          <select required value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value })} className="w-full border rounded-lg px-3 py-2">
            <option value="">Select product...</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>{p.name} ({p.sku}) — {p.current_stock} {p.unit}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Type *</label>
          <select required value={form.movement_type} onChange={(e) => setForm({ ...form, movement_type: e.target.value })} className="w-full border rounded-lg px-3 py-2">
            {allowedTypes.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
          {isStaff && !canIN && <p className="text-xs text-slate-500 mt-1">Staff: OUT, DEFECT, WASTE, RETURN only</p>}
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Quantity *</label>
          <input required type="number" min="0.01" step="0.01" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
        </div>
        <div className="md:col-span-2">
          <label className="block text-sm font-medium mb-1">Reason *</label>
          <input required value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} className="w-full border rounded-lg px-3 py-2" placeholder="Why is stock moving?" />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Reference No</label>
          <input value={form.reference_no} onChange={(e) => setForm({ ...form, reference_no: e.target.value })} className="w-full border rounded-lg px-3 py-2" placeholder="PO-000001, etc." />
        </div>
        <div className="md:col-span-2 lg:col-span-3">
          <button type="submit" disabled={submitting} className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-6 py-2.5 rounded-lg disabled:opacity-50">
            {submitting ? 'Saving...' : 'Record Movement'}
          </button>
        </div>
      </form>

      <div className="flex flex-wrap gap-3">
        <input type="search" placeholder="Search movements..." value={search} onChange={(e) => setSearch(e.target.value)} className="border rounded-lg px-4 py-2 flex-1 min-w-[200px]" />
        <select value={filterType} onChange={(e) => setFilterType(e.target.value)} className="border rounded-lg px-3 py-2">
          <option value="">All Types</option>
          {MOVEMENT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
        <select value={filterProduct} onChange={(e) => setFilterProduct(e.target.value)} className="border rounded-lg px-3 py-2">
          <option value="">All Products</option>
          {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-lg font-semibold">Movement History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-4 py-3 text-left">Time</th>
                <th className="px-4 py-3 text-left">Product</th>
                <th className="px-4 py-3 text-left">Type</th>
                <th className="px-4 py-3 text-left">Qty</th>
                <th className="px-4 py-3 text-left">Reason</th>
                <th className="px-4 py-3 text-left">Reference</th>
                <th className="px-4 py-3 text-left">By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">Loading...</td></tr>
              ) : movements.length === 0 ? (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">No movements found.</td></tr>
              ) : (
                movements.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">{new Date(m.timestamp).toLocaleString()}</td>
                    <td className="px-4 py-3 font-medium">{m.product_name}</td>
                    <td className={`px-4 py-3 font-semibold ${TYPE_COLORS[m.movement_type] || ''}`}>{m.movement_type}</td>
                    <td className="px-4 py-3">{m.quantity}</td>
                    <td className="px-4 py-3 text-slate-600 max-w-xs truncate">{m.reason}</td>
                    <td className="px-4 py-3 font-mono text-xs">{m.reference_no || '—'}</td>
                    <td className="px-4 py-3">{m.performed_by_name}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={chapliOpen} title="🍞 Chapli — Bulk Stock IN" onClose={() => setChapliOpen(false)} wide>
        <p className="text-sm text-slate-500 mb-4">Add multiple products in one batch. Each row creates a separate IN movement.</p>
        <div className="space-y-3">
          {bulkRows.map((row, idx) => (
            <div key={idx} className="grid grid-cols-1 md:grid-cols-3 gap-2 items-end">
              <select value={row.product} onChange={(e) => { const r = [...bulkRows]; r[idx].product = e.target.value; setBulkRows(r); }} className="border rounded-lg px-3 py-2">
                <option value="">Product...</option>
                {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <input type="number" min="0.01" step="0.01" placeholder="Qty" value={row.quantity} onChange={(e) => { const r = [...bulkRows]; r[idx].quantity = e.target.value; setBulkRows(r); }} className="border rounded-lg px-3 py-2" />
              <input placeholder="Reason" value={row.reason} onChange={(e) => { const r = [...bulkRows]; r[idx].reason = e.target.value; setBulkRows(r); }} className="border rounded-lg px-3 py-2" />
            </div>
          ))}
        </div>
        <div className="flex gap-2 mt-4">
          <button type="button" onClick={() => setBulkRows([...bulkRows, { product: '', quantity: '', reason: 'Bulk stock IN' }])} className="text-blue-600 text-sm">+ Add Row</button>
        </div>
        <div className="flex gap-3 mt-6">
          <button type="button" onClick={handleChapliSubmit} disabled={submitting} className="bg-amber-500 text-white px-6 py-2 rounded-lg font-medium">
            {submitting ? 'Processing...' : 'Submit Bulk IN'}
          </button>
          <button type="button" onClick={() => setChapliOpen(false)} className="border px-6 py-2 rounded-lg">Cancel</button>
        </div>
      </Modal>
    </div>
  );
}
