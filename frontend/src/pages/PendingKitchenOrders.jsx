import { useEffect, useState } from 'react';
import { kitchenAPI } from '../api/index';

export default function PendingKitchenOrders() {
  const [orders, setOrders] = useState([]);
  const [approvedQty, setApprovedQty] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadOrders = async () => {
    setLoading(true);
    try {
      const { data } = await kitchenAPI.listOrders({ status: 'pending' });
      setOrders(data);
      const qtyMap = {};
      data.forEach((order) => {
        order.items.forEach((item) => {
          qtyMap[item.id] = item.quantity_approved ?? item.quantity_requested;
        });
      });
      setApprovedQty(qtyMap);
    } catch {
      setError('Failed to load pending orders.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
  }, []);

  const handleQtyChange = (itemId, value) => {
    setApprovedQty((prev) => ({ ...prev, [itemId]: value }));
  };

  const handleApprove = async (orderId) => {
    const order = orders.find((o) => o.id === orderId);
    if (!order) return;
    try {
      await kitchenAPI.approve(orderId, {
        items: order.items.map((item) => ({
          id: item.id,
          quantity_approved: approvedQty[item.id],
        })),
      });
      await loadOrders();
    } catch (err) {
      alert(err.response?.data?.detail || 'Approval failed.');
    }
  };

  const handleReject = async (orderId) => {
    try {
      await kitchenAPI.reject(orderId);
      await loadOrders();
    } catch (err) {
      alert(err.response?.data?.detail || 'Rejection failed.');
    }
  };

  if (loading) return <div className="text-slate-500">Loading pending orders...</div>;
  if (error) return <div className="text-red-600">{error}</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Pending Kitchen Orders</h1>
        <p className="text-slate-500 mt-1">Review and approve kitchen stock requests</p>
      </div>

      {orders.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-400">
          No pending orders.
        </div>
      ) : (
        orders.map((order) => (
          <div key={order.id} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex flex-wrap justify-between gap-4 mb-4">
              <div>
                <h2 className="text-lg font-semibold">Order #{order.id}</h2>
                <p className="text-sm text-slate-500">
                  Placed by <strong>{order.ordered_by_name}</strong> on{' '}
                  {new Date(order.created_at).toLocaleString()}
                </p>
                {order.notes && <p className="text-sm text-slate-600 mt-1">Notes: {order.notes}</p>}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => handleApprove(order.id)}
                  className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium"
                >
                  Approve
                </button>
                <button
                  onClick={() => handleReject(order.id)}
                  className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm font-medium"
                >
                  Reject
                </button>
              </div>
            </div>

            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
                <tr>
                  <th className="px-4 py-2 text-left">Product</th>
                  <th className="px-4 py-2 text-left">In Stock</th>
                  <th className="px-4 py-2 text-left">Requested</th>
                  <th className="px-4 py-2 text-left">Approve Qty</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {order.items.map((item) => (
                  <tr key={item.id}>
                    <td className="px-4 py-3 font-medium">{item.product_name}</td>
                    <td className="px-4 py-3">{item.current_stock} {item.unit}</td>
                    <td className="px-4 py-3">{item.quantity_requested}</td>
                    <td className="px-4 py-3">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        value={approvedQty[item.id] ?? ''}
                        onChange={(e) => handleQtyChange(item.id, e.target.value)}
                        className="w-24 border border-slate-300 rounded px-2 py-1"
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))
      )}
    </div>
  );
}
