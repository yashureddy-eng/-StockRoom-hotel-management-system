import { useEffect, useState } from 'react';
import storeAPI from '../api/store';

const dateFormatter = (value) => {
  if (!value) return '—';
  try {
    return new Date(value).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  } catch {
    return value;
  }
};

export default function PurchaseApprovedRequests() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await storeAPI.listPurchaseRequests({ status: 'pending_purchase' });
      const data = Array.isArray(response.data) ? response.data : response.data.results || [];
      setRequests(data);
    } catch (err) {
      console.error(err);
      setError('Unable to load approved purchase requests.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markAsOrdered = async (id) => {
    try {
      await storeAPI.convertToPO(id, '');
      load();
    } catch (err) {
      console.error(err);
      setError('Unable to mark request as ordered.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Approved Requests</h1>
        <p className="text-slate-500 mt-1">Pending purchase requests awaiting order creation.</p>
      </div>

      {error && (
        <div className="rounded-3xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      <div className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full text-left text-sm text-slate-700">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3">Request No.</th>
              <th className="px-4 py-3">Lines</th>
              <th className="px-4 py-3">Raised By</th>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {loading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">Loading…</td>
              </tr>
            ) : requests.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">No approved requests found.</td>
              </tr>
            ) : (
              requests.map((req) => (
                <tr key={req.id} className="hover:bg-slate-50">
                  <td className="px-4 py-4 font-semibold text-slate-900">{req.request_no || req.id}</td>
                  <td className="px-4 py-4">
                    <div className="space-y-2">
                      {req.lines?.map((line) => (
                        <div key={line.id || `${line.product}-${line.quantity_approved}`} className="rounded-2xl bg-slate-50 p-3 text-slate-700">
                          <p className="text-sm font-medium">{line.product_name || line.product || 'Ingredient'}</p>
                          <p className="text-xs text-slate-500">Approved qty: {line.quantity_approved ?? line.quantity_requested}</p>
                        </div>
                      ))}
                    </div>
                  </td>
                  <td className="px-4 py-4 text-slate-700">{req.requested_by_name || req.requested_by || 'Unknown'}</td>
                  <td className="px-4 py-4 text-slate-700">{dateFormatter(req.created_at || req.created || req.requested_at)}</td>
                  <td className="px-4 py-4">
                    <button
                      type="button"
                      onClick={() => markAsOrdered(req.id)}
                      className="rounded-2xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
                    >
                      Mark as Ordered
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
