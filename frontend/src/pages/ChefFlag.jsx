import { useEffect, useState } from 'react';
import { productsAPI } from '../api/index';
import storeAPI from '../api/store';

const STATUS_STYLES = {
  pending_fb: 'bg-amber-100 text-amber-800',
  pending_purchase: 'bg-sky-100 text-sky-800',
  converted: 'bg-emerald-100 text-emerald-800',
  rejected: 'bg-red-100 text-red-800',
};

const STATUS_LABELS = {
  pending_fb: 'Pending F&B approval',
  pending_purchase: 'Pending purchase',
  converted: 'Converted',
  rejected: 'Rejected',
};

const emptyLine = () => ({ product: '', quantity_requested: '' });

export default function ChefFlag() {
  const [products, setProducts] = useState([]);
  const [lines, setLines] = useState([emptyLine()]);
  const [notes, setNotes] = useState('');
  const [requests, setRequests] = useState([]);
  const [success, setSuccess] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    loadProducts();
    loadRequests();
  }, []);

  const loadProducts = async () => {
    try {
      const response = await productsAPI.list();
      const data = Array.isArray(response.data) ? response.data : response.data.results || [];
      setProducts(data);
    } catch (err) {
      console.error(err);
    }
  };

  const loadRequests = async () => {
    try {
      const response = await storeAPI.listPurchaseRequests();
      const data = Array.isArray(response.data) ? response.data : response.data.results || [];
      setRequests(data);
    } catch (err) {
      console.error(err);
    }
  };

  const updateLine = (index, field, value) => {
    setLines((current) => {
      const next = [...current];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const addLine = () => {
    setLines((current) => [...current, emptyLine()]);
  };

  const submitRequest = async () => {
    const filteredLines = lines
      .map((line) => ({
        product: line.product,
        quantity_requested: line.quantity_requested,
      }))
      .filter((line) => line.product && line.quantity_requested);

    if (!filteredLines.length) {
      setError('Please add at least one ingredient and quantity.');
      return;
    }

    setError('');
    setSaving(true);

    try {
      await storeAPI.createPurchaseRequest({
        status: 'pending_fb',
        notes,
        lines: filteredLines.map((line) => ({
          product: Number(line.product),
          quantity_requested: Number(line.quantity_requested),
        })),
      });
      setSuccess(true);
      setNotes('');
      setLines([emptyLine()]);
      loadRequests();
      window.setTimeout(() => setSuccess(false), 4000);
    } catch (err) {
      console.error(err);
      setError('Unable to submit request. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 px-4 py-6 sm:px-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-bold text-slate-900">Chef purchase requests</h1>
        <p className="text-sm text-slate-500">
          Raise ingredient purchase requests for the store team and track the latest request statuses.
        </p>
      </div>

      <div className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">New purchase request</h2>
            <p className="text-sm text-slate-500">Add one or more ingredients and submit for F&B approval.</p>
          </div>
          <div className="rounded-full bg-slate-100 px-4 py-2 text-sm font-medium text-slate-700">
            Tap target: 48px min
          </div>
        </div>

        {success && (
          <div className="rounded-2xl bg-emerald-100 px-4 py-3 text-sm text-emerald-800">
            Request submitted successfully.
          </div>
        )}

        {error && (
          <div className="rounded-2xl bg-red-100 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <div className="space-y-4">
          {lines.map((line, index) => (
            <div key={index} className="space-y-3 rounded-3xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
                <label className="block w-full">
                  <span className="text-sm font-medium text-slate-700">Ingredient</span>
                  <select
                    value={line.product}
                    onChange={(event) => updateLine(index, 'product', event.target.value)}
                    className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 focus:border-blue-400 focus:outline-none"
                  >
                    <option value="">Select ingredient</option>
                    {products.map((product) => (
                      <option key={product.id} value={product.id}>
                        {product.name} — stock: {product.current_stock ?? 0} {product.unit || ''}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="block w-full sm:w-40">
                  <span className="text-sm font-medium text-slate-700">Quantity</span>
                  <input
                    type="number"
                    min="1"
                    step="1"
                    value={line.quantity_requested}
                    onChange={(event) => updateLine(index, 'quantity_requested', event.target.value)}
                    className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 focus:border-blue-400 focus:outline-none"
                    placeholder="Amount"
                  />
                </label>
              </div>
            </div>
          ))}
        </div>

        <button
          type="button"
          onClick={addLine}
          className="inline-flex w-full items-center justify-center rounded-2xl border border-slate-300 bg-white px-4 py-4 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 sm:w-auto"
        >
          + Add another
        </button>

        <div className="space-y-2">
          <label className="block text-sm font-medium text-slate-700">Notes</label>
          <textarea
            rows={4}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Add optional notes for the purchase team"
            className="w-full rounded-3xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 focus:border-blue-400 focus:outline-none"
          />
        </div>

        <button
          type="button"
          onClick={submitRequest}
          disabled={saving}
          className="inline-flex w-full items-center justify-center rounded-3xl bg-blue-600 px-4 py-4 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-400"
        >
          {saving ? 'Submitting...' : 'Submit request'}
        </button>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between gap-4 rounded-3xl bg-slate-100 px-4 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Recent purchase requests</h2>
            <p className="text-sm text-slate-500">Latest requests created by your kitchen team.</p>
          </div>
          <button
            type="button"
            onClick={loadRequests}
            className="rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
          >
            Refresh
          </button>
        </div>

        {requests.length === 0 ? (
          <div className="rounded-3xl border border-slate-200 bg-white px-4 py-6 text-center text-sm text-slate-500">
            No recent requests found.
          </div>
        ) : (
          <div className="space-y-4">
            {requests.map((request) => (
              <div key={request.id} className="rounded-3xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Request #{request.id}</p>
                    <p className="text-sm text-slate-500">{request.requested_by_name || request.requested_by || 'Chef'}</p>
                  </div>
                  <span className={`inline-flex rounded-full px-3 py-2 text-xs font-semibold ${STATUS_STYLES[request.status] || 'bg-slate-100 text-slate-700'}`}>
                    {STATUS_LABELS[request.status] || request.status}
                  </span>
                </div>

                <div className="mt-4 space-y-2 text-sm text-slate-600">
                  {request.notes ? <p className="whitespace-pre-line">{request.notes}</p> : <p className="text-slate-400">No notes provided.</p>}
                  <div className="rounded-2xl bg-slate-50 p-3">
                    <p className="text-sm font-semibold text-slate-800">Items</p>
                    <ul className="mt-2 space-y-2 text-sm text-slate-700">
                      {request.lines?.map((line) => (
                        <li key={line.id || `${line.product}-${line.quantity_requested}`} className="flex flex-col gap-1 rounded-2xl border border-slate-200 bg-white p-3">
                          <span>{line.product_name || line.product || 'Ingredient'}</span>
                          <span className="text-slate-500">Qty requested: {line.quantity_requested}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
