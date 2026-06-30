import { useEffect, useMemo, useState } from 'react';
import { productsAPI, stockAPI } from '../api/index';

const FILTER_OPTIONS = [
  { key: 'all', label: 'All' },
  { key: 'low', label: 'Low stock' },
  { key: 'ok', label: 'OK stock' },
];

function formatEstimate(days, isLowStock) {
  if (days == null) {
    return isLowStock ? 'Low' : 'No estimate';
  }
  const rounded = Math.ceil(days);
  if (days < 1) return 'Runs out today';
  if (days <= 2) return `~${rounded}d left`;
  if (days <= 5) return `~${rounded}d left`;
  return `~${rounded}d left`;
}

function pillClass(days, isLowStock) {
  if (days == null) {
    return isLowStock ? 'bg-red-100 text-red-800' : 'bg-slate-100 text-slate-700';
  }
  if (days < 1) return 'bg-red-100 text-red-800';
  if (days <= 2) return 'bg-red-100 text-red-800';
  if (days <= 5) return 'bg-amber-100 text-amber-800';
  return 'bg-emerald-100 text-emerald-800';
}

function normalizeLocation(value) {
  if (!value) return 'Unknown';
  return value.replace(/_/g, ' ');
}

export default function ChefStockView() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    Promise.all([
      productsAPI.list(),
      stockAPI.balances().catch(() => ({ data: [] })),
    ])
      .then(([productsResponse, balancesResponse]) => {
        const productsData = Array.isArray(productsResponse.data)
          ? productsResponse.data
          : productsResponse.data.results || [];
        const balancesData = Array.isArray(balancesResponse.data)
          ? balancesResponse.data
          : balancesResponse.data.results || [];

        const balanceMap = new Map();
        balancesData.forEach((balance) => {
          const name = balance?.ingredient?.name;
          if (name) {
            balanceMap.set(name.toLowerCase(), balance);
          }
        });

        setProducts(productsData.map((product) => {
          const balance = balanceMap.get(product.name?.toLowerCase());
          return {
            ...product,
            estimate_days: balance?.days_remaining ?? null,
            estimate_label: balance?.label ?? null,
          };
        }));
      })
      .catch(() => setProducts([]))
      .finally(() => setLoading(false));
  }, []);

  const lowStockCount = useMemo(
    () => products.filter((p) => p.is_low_stock).length,
    [products],
  );

  const filteredProducts = useMemo(() => {
    const term = query.trim().toLowerCase();
    return products.filter((product) => {
      if (filter === 'low' && !product.is_low_stock) return false;
      if (filter === 'ok' && product.is_low_stock) return false;
      if (!term) return true;
      return (
        product.name?.toLowerCase().includes(term) ||
        product.sku?.toLowerCase().includes(term) ||
        normalizeLocation(product.storage_location).toLowerCase().includes(term)
      );
    });
  }, [products, filter, query]);

  const groupedByLocation = useMemo(() => {
    return filteredProducts.reduce((groups, product) => {
      const location = normalizeLocation(product.storage_location);
      if (!groups[location]) groups[location] = [];
      groups[location].push(product);
      return groups;
    }, {});
  }, [filteredProducts]);

  if (loading) return <div className="text-slate-500">Loading stock levels...</div>;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Stock Levels</h1>
            <p className="text-slate-500 mt-1">Read-only view of current inventory</p>
          </div>
          <div className="flex flex-wrap gap-2 items-center">
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              Low stock count: {lowStockCount}
            </span>
          </div>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-[1fr_auto] items-end">
        <div className="flex flex-wrap gap-2 items-center">
          {FILTER_OPTIONS.map((option) => (
            <button
              key={option.key}
              type="button"
              onClick={() => setFilter(option.key)}
              className={`rounded-full px-4 py-2 text-sm font-medium ${filter === option.key ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}
            >
              {option.label}
            </button>
          ))}
        </div>
        <div className="w-full sm:w-72">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search product, SKU, location..."
            className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm shadow-sm focus:border-blue-400 focus:outline-none"
          />
        </div>
      </div>

      {Object.keys(groupedByLocation).length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-slate-500">
          No products match the current search or filter.
        </div>
      ) : (
        Object.entries(groupedByLocation).map(([location, items]) => (
          <section key={location} className="space-y-3">
            <div className="flex items-center justify-between rounded-2xl bg-slate-50 px-4 py-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">{location}</p>
                <p className="text-xs text-slate-500">{items.length} product{items.length === 1 ? '' : 's'}</p>
              </div>
            </div>
            <div className="grid gap-3">
              {items.map((product) => {
                const days = product.estimate_days;
                const estimateText = formatEstimate(days, product.is_low_stock);
                return (
                  <div key={product.id} className={`rounded-2xl border px-4 py-4 shadow-sm ${product.is_low_stock ? 'border-red-100 bg-red-50' : 'border-slate-200 bg-white'}`}>
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <p className="font-semibold text-slate-900">{product.name}</p>
                        <p className="text-sm text-slate-500">SKU: {product.sku}</p>
                      </div>
                      <div className="flex flex-wrap gap-2 items-center">
                        <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium text-slate-700">
                          {product.current_stock} {product.unit}
                        </span>
                        <span className={`rounded-full px-3 py-1 text-sm font-semibold ${pillClass(days, product.is_low_stock)}`}>
                          {estimateText}
                        </span>
                      </div>
                    </div>
                    <div className="mt-3 grid gap-3 sm:grid-cols-2">
                      <div className="text-sm text-slate-500">
                        Location: {normalizeLocation(product.storage_location)}
                      </div>
                      <div className="text-sm text-slate-500">
                        Expiry: {product.expiry_date || '—'}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        ))
      )}
    </div>
  );
}
