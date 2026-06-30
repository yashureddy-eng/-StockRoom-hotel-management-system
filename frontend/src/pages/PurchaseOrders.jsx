import { useEffect, useMemo, useState } from 'react';
import { suppliersAPI } from '../api/index';

const currencyFormatter = (value) =>
  Number(value || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });

export default function PurchaseOrders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    suppliersAPI.purchaseOrders()
      .then(({ data }) => {
        if (!active) return;
        const list = Array.isArray(data) ? data : data.results || [];
        setOrders(list);
      })
      .catch((err) => {
        console.error(err);
        if (active) setError('Failed to load purchase orders.');
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const grouped = useMemo(() => {
    const groups = {};
    orders.forEach((order) => {
      const lines = Array.isArray(order.lines) ? order.lines : order.line ? [order.line] : [];
      if (!lines.length) {
        const line = order;
        const key = line.product_name || line.product?.name || `product-${line.product}`;
        groups[key] = groups[key] || { ingredient: key, totalQty: 0, suppliers: new Set(), leadTimes: new Set(), status: line.status || order.status || 'Unknown' };
        groups[key].totalQty += Number(line.quantity || line.quantity_requested || line.quantity_remaining || 0);
        if (order.supplier_name) groups[key].suppliers.add(order.supplier_name);
        if (order.supplier_lead_time_days != null) groups[key].leadTimes.add(order.supplier_lead_time_days);
      } else {
        lines.forEach((line) => {
          const key = line.product_name || line.product?.name || `product-${line.product}`;
          groups[key] = groups[key] || { ingredient: key, totalQty: 0, suppliers: new Set(), leadTimes: new Set(), status: line.status || order.status || 'Unknown' };
          groups[key].totalQty += Number(line.quantity || line.quantity_requested || line.quantity_remaining || 0);
          if (order.supplier_name) groups[key].suppliers.add(order.supplier_name);
          if (order.supplier_lead_time_days != null) groups[key].leadTimes.add(order.supplier_lead_time_days);
        });
      }
    });
    return Object.values(groups).map((group) => ({
      ...group,
      supplier: Array.from(group.suppliers).join(', ') || 'Unknown',
      lead_time: Array.from(group.leadTimes).join(', ') || 'Unknown',
    }));
  }, [orders]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Vendor Orders</h1>
        <p className="text-slate-500 mt-1">Grouped purchase order quantities by ingredient and vendor.</p>
      </div>

      {error && (
        <div className="rounded-3xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      <div className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full text-left text-sm text-slate-700">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3">Ingredient</th>
              <th className="px-4 py-3">Total Qty</th>
              <th className="px-4 py-3">Supplier</th>
              <th className="px-4 py-3">Lead Time</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {loading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">Loading…</td>
              </tr>
            ) : grouped.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">No purchase orders available.</td>
              </tr>
            ) : (
              grouped.map((row) => (
                <tr key={row.ingredient} className="hover:bg-slate-50">
                  <td className="px-4 py-4 align-top text-slate-700">{row.ingredient}</td>
                  <td className="px-4 py-4 align-top text-slate-700">{row.totalQty}</td>
                  <td className="px-4 py-4 align-top text-slate-700">{row.supplier}</td>
                  <td className="px-4 py-4 align-top text-slate-700">{row.lead_time}</td>
                  <td className="px-4 py-4 align-top text-slate-700">{row.status}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
