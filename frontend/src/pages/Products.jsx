import { useCallback, useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { categoriesAPI, productsAPI } from '../api/index';
import Modal from '../components/Modal';

const UNITS = [
  { value: 'kg', label: 'Kilogram' },
  { value: 'pcs', label: 'Pieces' },
  { value: 'litre', label: 'Litre' },
  { value: 'dozen', label: 'Dozen' },
  { value: 'packet', label: 'Packet' },
  { value: 'bottle', label: 'Bottle' },
];

const STORAGE = [
  { value: 'fridge', label: 'Fridge' },
  { value: 'freezer', label: 'Freezer' },
  { value: 'dry_store', label: 'Dry Store' },
  { value: 'counter', label: 'Counter' },
];

const emptyProduct = () => ({
  name: '',
  category: '',
  unit: 'pcs',
  min_stock_level: 10,
  par_level: 10,
  unit_cost: '',
  price: '',
  expiry_date: '',
  storage_location: 'dry_store',
  reorder_quantity: 0,
});

function formatCurrency(n) {
  return `₹${Number(n || 0).toFixed(2)}`;
}

export default function Products() {
  const { isAdmin, isManager } = useAuth();
  const canWrite = isAdmin || isManager;
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyProduct());
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [prodRes, catRes] = await Promise.all([
        productsAPI.list({ search: search || undefined }),
        categoriesAPI.list(),
      ]);
      setProducts(Array.isArray(prodRes.data) ? prodRes.data : prodRes.data.results || []);
      setCategories(Array.isArray(catRes.data) ? catRes.data : catRes.data.results || []);
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    const t = setTimeout(load, 300);
    return () => clearTimeout(t);
  }, [load]);

  const vitelo = useMemo(() => {
    const low = products.filter((p) => p.is_low_stock).length;
    const expiring = products.filter((p) => {
      if (!p.expiry_date) return false;
      const d = new Date(p.expiry_date);
      const diff = (d - new Date()) / 86400000;
      return diff >= 0 && diff <= 3;
    }).length;
    const totalValue = products.reduce((s, p) => s + Number(p.stock_value ?? p.current_stock * (p.unit_cost || p.price)), 0);
    const byStorage = STORAGE.map((s) => ({
      ...s,
      count: products.filter((p) => p.storage_location === s.value).length,
    }));
    const health = products.length
      ? Math.round(((products.length - low) / products.length) * 100)
      : 100;
    return { low, expiring, totalValue, byStorage, health };
  }, [products]);

  const openCreate = () => {
    setEditing(null);
    setForm(emptyProduct());
    setError('');
    setModalOpen(true);
  };

  const openEdit = (product) => {
    setEditing(product);
    setForm({
      name: product.name,
      category: product.category,
      unit: product.unit,
      min_stock_level: product.min_stock_level,
      par_level: product.par_level || product.min_stock_level,
      unit_cost: product.unit_cost ?? product.price,
      price: product.price,
      expiry_date: product.expiry_date || '',
      storage_location: product.storage_location,
      reorder_quantity: product.reorder_quantity || 0,
    });
    setError('');
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    const payload = {
      ...form,
      category: Number(form.category),
      min_stock_level: Number(form.min_stock_level),
      par_level: Number(form.par_level) || Number(form.min_stock_level),
      unit_cost: Number(form.unit_cost) || Number(form.price),
      price: Number(form.price) || Number(form.unit_cost),
      reorder_quantity: Number(form.reorder_quantity) || 0,
      expiry_date: form.expiry_date || null,
    };
    try {
      if (editing) {
        await productsAPI.update(editing.id, payload);
        setSuccess('Product updated.');
      } else {
        await productsAPI.create(payload);
        setSuccess('Product created.');
      }
      setModalOpen(false);
      load();
    } catch (err) {
      setError(err.response?.data?.name?.[0] || err.response?.data?.detail || 'Save failed.');
    }
  };

  const handleDelete = async (product) => {
    if (!window.confirm(`Delete "${product.name}"?`)) return;
    try {
      await productsAPI.delete(product.id);
      setSuccess('Product deleted.');
      load();
    } catch {
      setError('Cannot delete product (may have stock movements).');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Products</h1>
          <p className="text-slate-500 mt-1">Inventory CRUD with search and filters</p>
        </div>
        {canWrite && (
          <button type="button" onClick={openCreate} className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-5 py-2.5 rounded-lg">
            + Add Product
          </button>
        )}
      </div>

      {success && <div className="bg-green-50 text-green-700 px-4 py-3 rounded-lg text-sm">{success}</div>}
      {error && !modalOpen && <div className="bg-red-50 text-red-700 px-4 py-3 rounded-lg text-sm">{error}</div>}

      {/* Vitelo — vital stock intelligence */}
      <div className="bg-gradient-to-r from-indigo-600 to-blue-600 rounded-xl p-5 text-white">
        <h2 className="font-bold text-lg mb-3">⚡ Vitelo — Stock Vitals</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white/10 rounded-lg p-3">
            <p className="text-xs text-blue-100">Health Score</p>
            <p className="text-2xl font-bold">{vitelo.health}%</p>
          </div>
          <div className="bg-white/10 rounded-lg p-3">
            <p className="text-xs text-blue-100">Low Stock</p>
            <p className="text-2xl font-bold">{vitelo.low}</p>
          </div>
          <div className="bg-white/10 rounded-lg p-3">
            <p className="text-xs text-blue-100">Expiring (3 days)</p>
            <p className="text-2xl font-bold">{vitelo.expiring}</p>
          </div>
          <div className="bg-white/10 rounded-lg p-3">
            <p className="text-xs text-blue-100">Total Value</p>
            <p className="text-2xl font-bold">{formatCurrency(vitelo.totalValue)}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2 mt-3">
          {vitelo.byStorage.filter((s) => s.count > 0).map((s) => (
            <span key={s.value} className="text-xs bg-white/20 px-2 py-1 rounded-full">
              {s.label}: {s.count}
            </span>
          ))}
        </div>
      </div>

      <div className="flex gap-3">
        <input
          type="search"
          placeholder="Search by name, SKU, category..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 border border-slate-300 rounded-lg px-4 py-2"
        />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-4 py-3 text-left">SKU</th>
                <th className="px-4 py-3 text-left">Name</th>
                <th className="px-4 py-3 text-left">Category</th>
                <th className="px-4 py-3 text-left">Stock</th>
                <th className="px-4 py-3 text-left">Min</th>
                <th className="px-4 py-3 text-left">Unit Cost</th>
                <th className="px-4 py-3 text-left">Stock Value</th>
                <th className="px-4 py-3 text-left">Storage</th>
                <th className="px-4 py-3 text-left">Expiry</th>
                {canWrite && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={9} className="px-4 py-8 text-center text-slate-400">Loading...</td></tr>
              ) : products.length === 0 ? (
                <tr><td colSpan={9} className="px-4 py-8 text-center text-slate-400">No products found.</td></tr>
              ) : (
                products.map((p) => (
                  <tr key={p.id} className={`hover:bg-slate-50 ${p.is_low_stock ? 'bg-red-50/50' : ''}`}>
                    <td className="px-4 py-3 font-mono text-xs">{p.sku}</td>
                    <td className="px-4 py-3 font-medium">{p.name}</td>
                    <td className="px-4 py-3">{p.category_name}</td>
                    <td className="px-4 py-3">
                      <span className={p.is_low_stock ? 'text-red-600 font-bold' : ''}>{p.current_stock}</span>
                      <span className="text-slate-400 ml-1">{p.unit}</span>
                    </td>
                    <td className="px-4 py-3">{p.min_stock_level}</td>
                    <td className="px-4 py-3">{formatCurrency(p.unit_cost ?? p.price)}</td>
                    <td className="px-4 py-3">{formatCurrency(p.stock_value ?? p.current_stock * (p.unit_cost || p.price))}</td>
                    <td className="px-4 py-3 capitalize">{p.storage_location?.replace('_', ' ')}</td>
                    <td className="px-4 py-3">{p.expiry_date || '—'}</td>
                    {canWrite && (
                      <td className="px-4 py-3 text-right space-x-2">
                        <button type="button" onClick={() => openEdit(p)} className="text-blue-600 hover:underline">Edit</button>
                        <button type="button" onClick={() => handleDelete(p)} className="text-red-600 hover:underline">Delete</button>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={modalOpen} title={editing ? 'Edit Product' : 'Add Product'} onClose={() => setModalOpen(false)} wide>
        <form onSubmit={handleSave} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {error && <div className="md:col-span-2 text-red-600 text-sm bg-red-50 p-3 rounded-lg">{error}</div>}
          <div className="md:col-span-2">
            <label className="block text-sm font-medium mb-1">Name *</label>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Category *</label>
            <select required value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full border rounded-lg px-3 py-2">
              <option value="">Select...</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Unit</label>
            <select value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} className="w-full border rounded-lg px-3 py-2">
              {UNITS.map((u) => <option key={u.value} value={u.value}>{u.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Unit Cost (₹ per unit) *</label>
            <input required type="number" min="0" step="0.01" value={form.unit_cost} onChange={(e) => setForm({ ...form, unit_cost: e.target.value, price: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
            <p className="text-xs text-slate-500 mt-1">Used for inventory value and purchase expense — separate from P&amp;L profit</p>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Min Stock Level</label>
            <input type="number" min="0" value={form.min_stock_level} onChange={(e) => setForm({ ...form, min_stock_level: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Par Level</label>
            <input type="number" min="0" step="0.01" value={form.par_level} onChange={(e) => setForm({ ...form, par_level: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Reorder Quantity</label>
            <input type="number" min="0" value={form.reorder_quantity} onChange={(e) => setForm({ ...form, reorder_quantity: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Storage</label>
            <select value={form.storage_location} onChange={(e) => setForm({ ...form, storage_location: e.target.value })} className="w-full border rounded-lg px-3 py-2">
              {STORAGE.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Expiry Date</label>
            <input type="date" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          </div>
          <div className="md:col-span-2 flex gap-3 pt-2">
            <button type="submit" className="bg-blue-600 text-white px-6 py-2 rounded-lg font-medium">Save</button>
            <button type="button" onClick={() => setModalOpen(false)} className="border px-6 py-2 rounded-lg">Cancel</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
