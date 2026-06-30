import { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { productsAPI, reportsAPI, suppliersAPI } from '../api/index';
import Modal from '../components/Modal';

const emptySupplier = () => ({ name: '', contact_person: '', email: '', phone: '' });
const emptyPO = () => ({ supplier: '', product: '', quantity_ordered: '' });

export default function Suppliers() {
  const { isAdmin, isManager } = useAuth();
  const canWrite = isAdmin || isManager;
  const [suppliers, setSuppliers] = useState([]);
  const [orders, setOrders] = useState([]);
  const [products, setProducts] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [tab, setTab] = useState('suppliers');
  const [supplierModal, setSupplierModal] = useState(false);
  const [poModal, setPoModal] = useState(false);
  const [receiveModal, setReceiveModal] = useState(null);
  const [receiveQty, setReceiveQty] = useState('');
  const [editingSupplier, setEditingSupplier] = useState(null);
  const [supplierForm, setSupplierForm] = useState(emptySupplier());
  const [poForm, setPoForm] = useState(emptyPO());
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = useCallback(async () => {
    const [supRes, poRes, prodRes, sugRes] = await Promise.all([
      suppliersAPI.list(),
      suppliersAPI.purchaseOrders(),
      productsAPI.list(),
      canWrite ? reportsAPI.reorderSuggestions().catch(() => ({ data: { suggestions: [] } })) : Promise.resolve({ data: { suggestions: [] } }),
    ]);
    setSuppliers(Array.isArray(supRes.data) ? supRes.data : supRes.data.results || []);
    setOrders(Array.isArray(poRes.data) ? poRes.data : poRes.data.results || []);
    setProducts(Array.isArray(prodRes.data) ? prodRes.data : prodRes.data.results || []);
    setSuggestions(sugRes.data.suggestions || []);
  }, [canWrite]);

  useEffect(() => { load().catch(() => setError('Failed to load data.')); }, [load]);

  const saveSupplier = async (e) => {
    e.preventDefault();
    try {
      if (editingSupplier) {
        await suppliersAPI.update(editingSupplier.id, supplierForm);
        setSuccess('Supplier updated.');
      } else {
        await suppliersAPI.create(supplierForm);
        setSuccess('Supplier created.');
      }
      setSupplierModal(false);
      load();
    } catch {
      setError('Failed to save supplier.');
    }
  };

  const deleteSupplier = async (s) => {
    if (!window.confirm(`Delete ${s.name}?`)) return;
    try {
      await suppliersAPI.delete(s.id);
      setSuccess('Supplier deleted.');
      load();
    } catch {
      setError('Cannot delete supplier with purchase orders.');
    }
  };

  const createPO = async (e) => {
    e.preventDefault();
    try {
      await suppliersAPI.createPO({
        supplier: Number(poForm.supplier),
        product: Number(poForm.product),
        quantity_ordered: Number(poForm.quantity_ordered),
      });
      setSuccess('Purchase order created.');
      setPoModal(false);
      setPoForm(emptyPO());
      load();
    } catch {
      setError('Failed to create PO.');
    }
  };

  const createPOFromSuggestion = (s) => {
    setPoForm({ supplier: '', product: String(s.id), quantity_ordered: String(s.suggested_order_qty) });
    setPoModal(true);
  };

  const handleReceive = async () => {
    try {
      await suppliersAPI.receivePO(receiveModal.id, Number(receiveQty));
      setSuccess(`Received ${receiveQty} units — stock updated.`);
      setReceiveModal(null);
      setReceiveQty('');
      load();
    } catch (err) {
      setError(err.response?.data?.quantity?.[0] || err.response?.data?.detail || 'Receive failed.');
    }
  };

  const statusBadge = (status) => {
    const colors = { pending: 'bg-amber-100 text-amber-800', partial: 'bg-blue-100 text-blue-800', completed: 'bg-green-100 text-green-800' };
    return <span className={`px-2 py-0.5 rounded text-xs font-medium ${colors[status] || ''}`}>{status}</span>;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Suppliers & Purchase Orders</h1>
          <p className="text-slate-500 mt-1">Manage vendors and receive stock via POs</p>
        </div>
        {canWrite && (
          <div className="flex gap-2">
            <button type="button" onClick={() => { setEditingSupplier(null); setSupplierForm(emptySupplier()); setSupplierModal(true); }} className="border px-4 py-2 rounded-lg text-sm font-medium">+ Supplier</button>
            <button type="button" onClick={() => { setPoForm(emptyPO()); setPoModal(true); }} className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium">+ Purchase Order</button>
          </div>
        )}
      </div>

      {success && <div className="bg-green-50 text-green-700 px-4 py-3 rounded-lg text-sm">{success}</div>}
      {error && <div className="bg-red-50 text-red-700 px-4 py-3 rounded-lg text-sm">{error}</div>}

      {/* Chiyamani — smart reorder suggestions */}
      {canWrite && suggestions.length > 0 && (
        <div className="bg-gradient-to-r from-emerald-600 to-teal-600 rounded-xl p-5 text-white">
          <h2 className="font-bold text-lg mb-2">💎 Chiyamani — Smart Reorder Suggestions</h2>
          <p className="text-sm text-emerald-100 mb-3">{suggestions.length} products below minimum stock</p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {suggestions.slice(0, 6).map((s) => (
              <div key={s.id} className="bg-white/10 rounded-lg p-3 flex justify-between items-center">
                <div>
                  <p className="font-medium text-sm">{s.name}</p>
                  <p className="text-xs text-emerald-100">Stock: {s.current_stock} / Min: {s.min_stock_level}</p>
                  <p className="text-xs">Order: {s.suggested_order_qty} units (~₹{s.estimated_cost})</p>
                </div>
                <button type="button" onClick={() => createPOFromSuggestion(s)} className="bg-white text-emerald-700 text-xs font-bold px-3 py-1.5 rounded-lg shrink-0">
                  Create PO
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="flex gap-2 border-b border-slate-200">
        {['suppliers', 'orders'].map((t) => (
          <button key={t} type="button" onClick={() => setTab(t)} className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'}`}>
            {t === 'suppliers' ? 'Suppliers' : 'Purchase Orders'}
          </button>
        ))}
      </div>

      {tab === 'suppliers' && (
        <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-4 py-3 text-left">Name</th>
                <th className="px-4 py-3 text-left">Contact</th>
                <th className="px-4 py-3 text-left">Email</th>
                <th className="px-4 py-3 text-left">Phone</th>
                {canWrite && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {suppliers.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium">{s.name}</td>
                  <td className="px-4 py-3">{s.contact_person}</td>
                  <td className="px-4 py-3">{s.email}</td>
                  <td className="px-4 py-3">{s.phone}</td>
                  {canWrite && (
                    <td className="px-4 py-3 text-right space-x-2">
                      <button type="button" onClick={() => { setEditingSupplier(s); setSupplierForm(s); setSupplierModal(true); }} className="text-blue-600">Edit</button>
                      <button type="button" onClick={() => deleteSupplier(s)} className="text-red-600">Delete</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'orders' && (
        <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-4 py-3 text-left">PO #</th>
                <th className="px-4 py-3 text-left">Supplier</th>
                <th className="px-4 py-3 text-left">Product</th>
                <th className="px-4 py-3 text-left">Ordered</th>
                <th className="px-4 py-3 text-left">Received</th>
                <th className="px-4 py-3 text-left">Remaining</th>
                <th className="px-4 py-3 text-left">Status</th>
                {canWrite && <th className="px-4 py-3 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {orders.map((po) => (
                <tr key={po.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs">{po.po_number}</td>
                  <td className="px-4 py-3">{po.supplier_name}</td>
                  <td className="px-4 py-3">{po.product_name}</td>
                  <td className="px-4 py-3">{po.quantity_ordered}</td>
                  <td className="px-4 py-3">{po.quantity_received}</td>
                  <td className="px-4 py-3">{po.quantity_remaining}</td>
                  <td className="px-4 py-3">{statusBadge(po.status)}</td>
                  {canWrite && po.status !== 'completed' && (
                    <td className="px-4 py-3 text-right">
                      <button type="button" onClick={() => { setReceiveModal(po); setReceiveQty(String(po.quantity_remaining)); }} className="bg-green-600 text-white text-xs px-3 py-1.5 rounded-lg">
                        Receive Stock
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={supplierModal} title={editingSupplier ? 'Edit Supplier' : 'Add Supplier'} onClose={() => setSupplierModal(false)}>
        <form onSubmit={saveSupplier} className="space-y-4">
          {['name', 'contact_person', 'email', 'phone'].map((f) => (
            <div key={f}>
              <label className="block text-sm font-medium mb-1 capitalize">{f.replace('_', ' ')}</label>
              <input required type={f === 'email' ? 'email' : 'text'} value={supplierForm[f]} onChange={(e) => setSupplierForm({ ...supplierForm, [f]: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
            </div>
          ))}
          <button type="submit" className="bg-blue-600 text-white px-6 py-2 rounded-lg">Save</button>
        </form>
      </Modal>

      <Modal open={poModal} title="Create Purchase Order" onClose={() => setPoModal(false)}>
        <form onSubmit={createPO} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Supplier</label>
            <select required value={poForm.supplier} onChange={(e) => setPoForm({ ...poForm, supplier: e.target.value })} className="w-full border rounded-lg px-3 py-2">
              <option value="">Select...</option>
              {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Product</label>
            <select required value={poForm.product} onChange={(e) => setPoForm({ ...poForm, product: e.target.value })} className="w-full border rounded-lg px-3 py-2">
              <option value="">Select...</option>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Quantity Ordered</label>
            <input required type="number" min="0.01" step="0.01" value={poForm.quantity_ordered} onChange={(e) => setPoForm({ ...poForm, quantity_ordered: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <button type="submit" className="bg-blue-600 text-white px-6 py-2 rounded-lg">Create PO</button>
        </form>
      </Modal>

      <Modal open={!!receiveModal} title={`Receive — ${receiveModal?.po_number}`} onClose={() => setReceiveModal(null)}>
        <p className="text-sm text-slate-600 mb-3">
          {receiveModal?.product_name} — remaining: {receiveModal?.quantity_remaining}
        </p>
        <input type="number" min="0.01" step="0.01" max={receiveModal?.quantity_remaining} value={receiveQty} onChange={(e) => setReceiveQty(e.target.value)} className="w-full border rounded-lg px-3 py-2 mb-4" />
        <button type="button" onClick={handleReceive} className="bg-green-600 text-white px-6 py-2 rounded-lg w-full">Confirm Receive</button>
      </Modal>
    </div>
  );
}
