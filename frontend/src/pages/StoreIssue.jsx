import { useEffect, useState } from 'react';
import { productsAPI, storeAPI } from '../api/index';
import OfflineBanner from '../components/OfflineBanner';

const emptyLine = () => ({ product_id: '', quantity: '' });

export default function StoreIssue() {
  const [products, setProducts] = useState([]);
  const [lines, setLines] = useState([emptyLine(), emptyLine(), emptyLine()]);
  const [slipNo, setSlipNo] = useState('');
  const [manual, setManual] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    productsAPI.list().then(({ data }) => {
      setProducts(Array.isArray(data) ? data : data.results || []);
    });
  }, []);

  const updateLine = (idx, field, val) => {
    const next = [...lines];
    next[idx][field] = val;
    setLines(next);
  };

  const submit = async () => {
    setError('');
    setSubmitting(true);
    try {
      const valid = lines.filter((l) => l.product_id && l.quantity);
      if (!valid.length) {
        setError('Add at least one product and quantity.');
        return;
      }

      await storeAPI.createKitchenIssue({
        slip_no: slipNo,
        manual_entry: manual,
        notes: '',
        lines: valid.map((l) => ({
          product_id: Number(l.product_id),
          quantity: Number(l.quantity),
        })),
      });

      setSuccess('Issue recorded.');
      setLines([emptyLine(), emptyLine(), emptyLine()]);
      setSlipNo('');
      setManual(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create kitchen issue.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-lg mx-auto space-y-4 pb-8">
      <OfflineBanner />
      <div>
        <h1 className="text-2xl font-bold">🍳 Issue to Kitchen</h1>
        <p className="text-slate-500 text-sm">Fast issue-slip entry for busy store staff</p>
      </div>

      {success && <div className="bg-green-50 text-green-700 p-4 rounded-xl font-medium">{success}</div>}
      {error && <div className="bg-red-50 text-red-700 p-4 rounded-xl font-medium">{error}</div>}

      <div className="bg-white rounded-xl border p-4 space-y-4">
        <div className="flex gap-3">
          <input
            type="text"
            placeholder="Manual slip # (optional)"
            value={slipNo}
            onChange={(e) => setSlipNo(e.target.value)}
            className="flex-1 border rounded-xl px-4 py-3"
          />
          <label className="flex items-center gap-2 text-sm shrink-0">
            <input type="checkbox" checked={manual} onChange={(e) => setManual(e.target.checked)} />
            Manual
          </label>
        </div>

        {lines.map((line, idx) => (
          <div key={idx} className="flex gap-2">
            <select
              value={line.product_id}
              onChange={(e) => updateLine(idx, 'product_id', e.target.value)}
              className="flex-1 border rounded-xl px-3 py-3 text-base"
            >
              <option value="">Product...</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.current_stock})
                </option>
              ))}
            </select>
            <input
              type="number"
              min="0.01"
              step="0.01"
              placeholder="Qty"
              value={line.quantity}
              onChange={(e) => updateLine(idx, 'quantity', e.target.value)}
              className="w-24 border rounded-xl px-3 py-3 text-lg font-bold text-center"
            />
          </div>
        ))}

        <button type="button" onClick={() => setLines([...lines, emptyLine()])} className="text-blue-600 text-sm">
          + More items
        </button>

        <button
          type="button"
          onClick={submit}
          disabled={submitting}
          className="w-full bg-blue-600 text-white font-bold py-4 rounded-xl text-lg"
        >
          {submitting ? 'Issuing...' : '🚀 Issue to Kitchen'}
        </button>
      </div>
    </div>
  );
}
