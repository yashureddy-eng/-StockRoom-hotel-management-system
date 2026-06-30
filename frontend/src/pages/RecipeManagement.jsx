import { useEffect, useState } from 'react';
import { productsAPI } from '../api/index';
import Modal from '../components/Modal';

const UNIT_OPTIONS = [
  { value: 'kg', label: 'kg' },
  { value: 'pcs', label: 'piece' },
  { value: 'litre', label: 'litre' },
  { value: 'dozen', label: 'dozen' },
  { value: 'packet', label: 'packet' },
  { value: 'bottle', label: 'bottle' },
];

const emptyLine = () => ({ ingredient: '', ingredient_name: '', quantity: '1', unit: 'kg', note: '' });

export default function RecipeManagement() {
  const [products, setProducts] = useState([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [form, setForm] = useState({ lines: [emptyLine()] });
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const loadProducts = async () => {
    const { data } = await productsAPI.list();
    setProducts(Array.isArray(data) ? data : data.results || []);
  };

  useEffect(() => {
    loadProducts();
  }, []);

  const openEdit = async (product) => {
    setError('');
    setModalOpen(true);
    setEditingProduct(product);

    try {
      const { data } = await productsAPI.getRecipe(product.id);
      setForm({
        lines: Array.isArray(data) && data.length > 0
          ? data.map((line) => ({
              ingredient: String(line.ingredient),
              ingredient_name: line.ingredient_name || '',
              quantity: String(line.quantity),
              unit: line.unit || 'kg',
              note: line.note || '',
            }))
          : [emptyLine()],
      });
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load recipe.');
      setForm({ lines: [emptyLine()] });
    }
  };

  const updateLine = (index, updates) => {
    const next = [...form.lines];
    next[index] = { ...next[index], ...updates };
    setForm({ lines: next });
  };

  const saveRecipe = async () => {
    if (!editingProduct) {
      setError('No recipe selected.');
      return;
    }

    const lines = form.lines
      .filter((line) => line.ingredient)
      .map((line) => ({
        ingredient: Number(line.ingredient),
        quantity: Number(line.quantity) || 0,
        unit: line.unit,
        note: line.note || '',
      }));

    if (!lines.length) {
      setError('Add at least one ingredient line.');
      return;
    }

    setSaving(true);
    setError('');
    try {
      await productsAPI.updateRecipe(editingProduct.id, { lines });
      setModalOpen(false);
      setEditingProduct(null);
      loadProducts();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save recipe.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">📋 Menu Recipes</h1>
        <p className="text-slate-500 text-sm">Edit recipe ingredient lines for each menu item.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {products.map((product) => (
          <div key={product.id} className="bg-white border rounded-xl p-4">
            <div className="flex justify-between items-start gap-2">
              <div>
                <p className="font-bold">{product.name}</p>
                <p className="text-xs text-slate-500">SKU: {product.sku}</p>
              </div>
              <button
                type="button"
                onClick={() => openEdit(product)}
                className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded"
              >
                Edit Recipe
              </button>
            </div>
          </div>
        ))}
      </div>

      {modalOpen && editingProduct && (
        <Modal open={modalOpen} title={`Recipe: ${editingProduct.name}`} onClose={() => setModalOpen(false)}>
          <div className="space-y-4">
            {error && <div className="bg-red-50 text-red-700 p-3 rounded-lg text-sm">{error}</div>}
            {form.lines.map((line, idx) => (
              <div key={idx} className="border rounded-lg p-3 space-y-3 bg-slate-50">
                <select
                  value={line.ingredient}
                  onChange={(e) => {
                    const selectedProduct = products.find((p) => String(p.id) === e.target.value);
                    updateLine(idx, {
                      ingredient: e.target.value,
                      ingredient_name: selectedProduct?.name || '',
                      unit: selectedProduct?.unit || line.unit,
                    });
                  }}
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                >
                  <option value="">Select ingredient (product)...</option>
                  {products.map((product) => (
                    <option key={product.id} value={product.id}>
                      {product.name} ({product.unit})
                    </option>
                  ))}
                </select>
                <input
                  placeholder="Ingredient name"
                  value={line.ingredient_name}
                  onChange={(e) => updateLine(idx, { ingredient_name: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="number"
                    min="0.001"
                    step="0.001"
                    placeholder="Quantity"
                    value={line.quantity}
                    onChange={(e) => updateLine(idx, { quantity: e.target.value })}
                    className="border rounded-lg px-3 py-2 text-sm"
                  />
                  <select
                    value={line.unit}
                    onChange={(e) => updateLine(idx, { unit: e.target.value })}
                    className="border rounded-lg px-3 py-2 text-sm"
                  >
                    {UNIT_OPTIONS.map((unit) => (
                      <option key={unit.value} value={unit.value}>{unit.label}</option>
                    ))}
                  </select>
                </div>
                <input
                  placeholder="Note (optional)"
                  value={line.note}
                  onChange={(e) => updateLine(idx, { note: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                />
                {form.lines.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setForm({ lines: form.lines.filter((_, i) => i !== idx) })}
                    className="text-xs text-red-600"
                  >
                    Remove line
                  </button>
                )}
              </div>
            ))}

            <button
              type="button"
              onClick={() => setForm({ lines: [...form.lines, emptyLine()] })}
              className="text-sm text-blue-600 font-medium"
            >
              + Add ingredient
            </button>

            <button
              type="button"
              onClick={saveRecipe}
              disabled={saving}
              className="w-full bg-blue-600 text-white py-2.5 rounded-lg font-medium disabled:opacity-70"
            >
              {saving ? 'Saving...' : 'Save Recipe'}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
