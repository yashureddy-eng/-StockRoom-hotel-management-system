import { useEffect, useState } from 'react';
import { kitchenAPI, productsAPI } from '../api/index';

const emptyItem = () => ({ product: '', quantity_requested: '' });

export default function PlaceKitchenOrder() {
  const [products, setProducts] = useState([]);
  const [items, setItems] = useState([emptyItem()]);
  const [notes, setNotes] = useState('');
  const [myOrders, setMyOrders] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadData = async () => {
    const [productsRes, ordersRes] = await Promise.all([
      productsAPI.list(),
      kitchenAPI.myOrders(),
    ]);
    setProducts(productsRes.data);
    setMyOrders(ordersRes.data);
  };

  useEffect(() => {
    loadData().catch(() => setError('Failed to load data.'));
  }, []);

  const updateItem = (index, field, value) => {
    setItems((prev) => prev.map((item, i) => (i === index ? { ...item, [field]: value } : item)));
  };

  const addItem = () => setItems((prev) => [...prev, emptyItem()]);

  const removeItem = (index) => {
    setItems((prev) => (prev.length === 1 ? prev : prev.filter((_, i) => i !== index)));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccess('');
    try {
      await kitchenAPI.createOrder({
        notes,
        items: items.map((item) => ({
          product: Number(item.product),
          quantity_requested: item.quantity_requested,
        })),
      });
      setSuccess('Kitchen order submitted successfully.');
      setItems([emptyItem()]);
      setNotes('');
      await loadData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit order.');
    } finally {
      setLoading(false);
    }
  };

  const statusColor = {
    pending: 'bg-amber-100 text-amber-800',
    approved: 'bg-green-100 text-green-800',
    rejected: 'bg-red-100 text-red-800',
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Place Kitchen Order</h1>
        <p className="text-slate-500 mt-1">Request ingredients from stockroom</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        {error && <div className="text-red-600 text-sm bg-red-50 p-3 rounded-lg">{error}</div>}
        {success && <div className="text-green-700 text-sm bg-green-50 p-3 rounded-lg">{success}</div>}

        {items.map((item, index) => (
          <div key={index} className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
            <div className="md:col-span-7">
              <label className="block text-sm font-medium text-slate-700 mb-1">Product</label>
              <select
                required
                value={item.product}
                onChange={(e) => updateItem(index, 'product', e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-3 py-2"
              >
                <option value="">Select product</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} — stock: {p.current_stock} {p.unit}
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-3">
              <label className="block text-sm font-medium text-slate-700 mb-1">Quantity</label>
              <input
                required
                type="number"
                min="0.01"
                step="0.01"
                value={item.quantity_requested}
                onChange={(e) => updateItem(index, 'quantity_requested', e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-3 py-2"
              />
            </div>
            <div className="md:col-span-2">
              {items.length > 1 && (
                <button type="button" onClick={() => removeItem(index)} className="text-red-600 text-sm">
                  Remove
                </button>
              )}
            </div>
          </div>
        ))}

        <button type="button" onClick={addItem} className="text-blue-600 text-sm font-medium">
          + Add another item
        </button>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={2}
            className="w-full border border-slate-300 rounded-lg px-3 py-2"
            placeholder="Optional notes for the chef"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-6 py-2.5 rounded-lg disabled:opacity-50"
        >
          {loading ? 'Submitting...' : 'Submit Order'}
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-lg font-semibold">My Orders</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-6 py-3 text-left">Order #</th>
                <th className="px-6 py-3 text-left">Items</th>
                <th className="px-6 py-3 text-left">Status</th>
                <th className="px-6 py-3 text-left">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {myOrders.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-slate-400">No orders yet.</td>
                </tr>
              ) : (
                myOrders.map((order) => (
                  <tr key={order.id}>
                    <td className="px-6 py-3 font-medium">#{order.id}</td>
                    <td className="px-6 py-3">
                      {order.items.map((i) => `${i.product_name} (${i.quantity_requested})`).join(', ')}
                    </td>
                    <td className="px-6 py-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${statusColor[order.status]}`}>
                        {order.status}
                      </span>
                    </td>
                    <td className="px-6 py-3 text-slate-500">{new Date(order.created_at).toLocaleString()}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
