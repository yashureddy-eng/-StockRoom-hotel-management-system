import { useEffect, useState } from 'react';
import { productsAPI, stockAPI } from '../api/index';
import OfflineBanner from '../components/OfflineBanner';

export default function StoreWastage() {
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState({ product_id: '', quantity: '', movement_type: 'WASTE', reason: '', reference_no: '' });
  const [success, setSuccess] = useState('');

  useEffect(() => {
    productsAPI.list().then(({ data }) => setProducts(Array.isArray(data) ? data : data.results || []));
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    await stockAPI.wastage({
      property: null,
      ingredient: Number(form.product_id),
      quantity_entered: Number(form.quantity),
      unit_entered: undefined,
      note: form.reason,
      reference: form.reference_no,
      transaction_type: 'waste',
    });
    setSuccess(`${form.movement_type} recorded — tracked separately for cost reporting.`);
    setForm({ product_id: '', quantity: '', movement_type: 'WASTE', reason: '', reference_no: '' });
  };

  return (
    <div className="max-w-lg mx-auto space-y-6">
      <OfflineBanner />
      <div>
        <h1 className="text-2xl font-bold">🗑️ Wastage & Spoilage</h1>
        <p className="text-slate-500 text-sm">Separate from normal consumption — distinct cost reporting</p>
      </div>

      {success && <div className="bg-green-50 text-green-700 p-4 rounded-xl text-sm">{success}</div>}

      <form onSubmit={submit} className="bg-white border rounded-xl p-5 space-y-4">
        <div className="grid grid-cols-2 gap-2">
          <button type="button" onClick={() => setForm({ ...form, movement_type: 'WASTE' })} className={`py-3 rounded-xl font-medium ${form.movement_type === 'WASTE' ? 'bg-red-600 text-white' : 'border'}`}>
            Wastage
          </button>
          <button type="button" onClick={() => setForm({ ...form, movement_type: 'SPOILAGE' })} className={`py-3 rounded-xl font-medium ${form.movement_type === 'SPOILAGE' ? 'bg-orange-600 text-white' : 'border'}`}>
            Spoilage
          </button>
        </div>
        <select required value={form.product_id} onChange={(e) => setForm({ ...form, product_id: e.target.value })} className="w-full border rounded-xl px-4 py-3">
          <option value="">Select product...</option>
          {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.current_stock} {p.unit})</option>)}
        </select>
        <input required type="number" min="0.01" step="0.01" placeholder="Quantity" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} className="w-full border rounded-xl px-4 py-3 text-lg" />
        <input required placeholder="Reason (required for audit)" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} className="w-full border rounded-xl px-4 py-3" />
        <input placeholder="Reference #" value={form.reference_no} onChange={(e) => setForm({ ...form, reference_no: e.target.value })} className="w-full border rounded-xl px-4 py-3" />
        <button type="submit" className="w-full bg-red-600 text-white font-bold py-4 rounded-xl text-lg">Record {form.movement_type === 'SPOILAGE' ? 'Spoilage' : 'Wastage'}</button>
      </form>

      <div className="text-xs text-slate-500 bg-slate-50 p-4 rounded-xl">
        <p><strong>WASTE</strong> — preparation waste, dropped items, customer returns</p>
        <p className="mt-1"><strong>SPOILAGE</strong> — expired, spoiled, temperature abuse</p>
      </div>
    </div>
  );
}
