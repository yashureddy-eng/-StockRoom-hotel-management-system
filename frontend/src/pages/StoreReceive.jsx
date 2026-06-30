import { useEffect, useState } from 'react';
import { productsAPI, suppliersAPI, stockAPI, storeAPI } from '../api/index';
import OfflineBanner from '../components/OfflineBanner';


const emptyLine = () => ({ product_id: '', quantity_received: '', quantity_short: '0', quantity_damaged: '0', notes: '' });

export default function StoreReceive() {
  const [pos, setPos] = useState([]);
  const [purchaseRequests, setPurchaseRequests] = useState([]);
  const [products, setProducts] = useState([]);
  const [poId, setPoId] = useState('');
  const [prId, setPrId] = useState('');
  const [lines, setLines] = useState([emptyLine()]);
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([suppliersAPI.purchaseOrders(), productsAPI.list(), storeAPI.listPurchaseRequests({ status: 'pending_purchase' })]).then(([poRes, prodRes, prRes]) => {
      const allPos = Array.isArray(poRes.data) ? poRes.data : poRes.data.results || [];
      setPos(allPos.filter((p) => p.status !== 'completed'));
      setProducts(Array.isArray(prodRes.data) ? prodRes.data : prodRes.data.results || []);
      const reqs = Array.isArray(prRes.data) ? prRes.data : prRes.data.results || [];
      setPurchaseRequests(reqs);
    });
  }, []);

  const loadPR = (id) => {
    setPrId(id);
    setPoId('');
    const pr = purchaseRequests.find((p) => String(p.id) === String(id));
    if (pr?.lines?.length) {
      setLines(pr.lines.map((l) => ({
        product_id: String(l.product),
        quantity_received: String(l.quantity_approved || l.quantity_requested),
        quantity_short: '0',
        quantity_damaged: '0',
        notes: '',
      })));
    }
  };

  const loadPO = (id) => {
    setPoId(id);
    setPrId('');
    const po = pos.find((p) => String(p.id) === String(id));
    if (po) {
      setLines([{
        product_id: String(po.product),
        quantity_received: String(po.quantity_remaining),
        quantity_short: '0',
        quantity_damaged: '0',
        notes: '',
      }]);
    }
  };

  const updateLine = (idx, field, value) => {
    const next = [...lines];
    next[idx][field] = value;
    setLines(next);
  };

  const submit = async () => {
    setSubmitting(true);
    setError('');
    try {
      // Map lines to multiple /stock/receive/ calls for each ingredient
      for (const l of lines.filter((l) => l.product_id)) {
        const payload = {
          property: null,
          ingredient: Number(l.product_id),
          quantity_entered: Number(l.quantity_received || 0),
          unit_entered:  l.unit_entered || undefined,
          unit_cost: null,
          reference: prId ? `PR-${prId}` : (poId ? `PO-${poId}` : 'SMOKE-RECEIVE'),
          expected_quantity: Number(l.quantity_received || 0) + Number(l.quantity_short || 0),
          is_short_delivery: Number(l.quantity_short || 0) > 0,
        };
        await stockAPI.receive(payload);
      }
      setSuccess('Delivery recorded. Stock updated.');
      setLines([emptyLine()]);
      setPoId('');
      setPrId('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to record delivery.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-lg mx-auto space-y-4 pb-8">
      <OfflineBanner />
      <div>
        <h1 className="text-2xl font-bold">📦 Receive Delivery</h1>
        <p className="text-slate-500 text-sm">Mobile-friendly — under 3 minutes</p>
      </div>

      {success && <div className="bg-green-50 text-green-700 p-4 rounded-xl text-sm font-medium">{success}</div>}
      {error && <div className="bg-red-50 text-red-700 p-4 rounded-xl text-sm">{error}</div>}

      <div className="bg-white rounded-xl border p-4 space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">Link to Purchase Request</label>
          <select value={prId} onChange={(e) => loadPR(e.target.value)} className="w-full border rounded-xl px-4 py-3 text-base">
            <option value="">No request</option>
            {purchaseRequests.map((p) => (
              <option key={p.id} value={p.id}>{p.request_no} — {p.requested_by_name}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Link to Purchase Order</label>
          <select value={poId} onChange={(e) => loadPO(e.target.value)} className="w-full border rounded-xl px-4 py-3 text-base">
            <option value="">No PO / Ad-hoc delivery</option>
            {pos.map((p) => (
              <option key={p.id} value={p.id}>{p.po_number} — {p.product_name} (rem: {p.quantity_remaining})</option>
            ))}
          </select>
        </div>

        {lines.map((line, idx) => (
          <div key={idx} className="border rounded-xl p-4 space-y-3 bg-slate-50">
            <select value={line.product_id} onChange={(e) => updateLine(idx, 'product_id', e.target.value)} className="w-full border rounded-xl px-4 py-3 text-base">
              <option value="">Select product...</option>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="text-xs text-green-700 font-medium">Received</label>
                <input type="number" min="0" step="0.01" value={line.quantity_received} onChange={(e) => updateLine(idx, 'quantity_received', e.target.value)} className="w-full border rounded-lg px-3 py-3 text-lg font-bold" />
              </div>
              <div>
                <label className="text-xs text-amber-700 font-medium">Short</label>
                <input type="number" min="0" step="0.01" value={line.quantity_short} onChange={(e) => updateLine(idx, 'quantity_short', e.target.value)} className="w-full border border-amber-200 rounded-lg px-3 py-3" />
              </div>
              <div>
                <label className="text-xs text-red-700 font-medium">Damaged</label>
                <input type="number" min="0" step="0.01" value={line.quantity_damaged} onChange={(e) => updateLine(idx, 'quantity_damaged', e.target.value)} className="w-full border border-red-200 rounded-lg px-3 py-3" />
              </div>
            </div>
          </div>
        ))}

        <button type="button" onClick={() => setLines([...lines, emptyLine()])} className="text-blue-600 text-sm font-medium">+ Add another item</button>

        <textarea placeholder="Delivery notes..." value={notes} onChange={(e) => setNotes(e.target.value)} className="w-full border rounded-xl px-4 py-3" rows={2} />

        <button type="button" onClick={submit} disabled={submitting} className="w-full bg-green-600 text-white font-bold py-4 rounded-xl text-lg disabled:opacity-50">
          {submitting ? 'Saving...' : '✅ Confirm Receipt'}
        </button>
      </div>
    </div>
  );
}
