import { useEffect, useState } from 'react';
import { reportsAPI } from '../api/index';
import { downloadFromAPI } from '../utils/csv';

const TABS = [
  { id: 'summary', label: 'Stock Summary', exportType: 'summary' },
  { id: 'defects', label: 'Defect Report', exportType: 'defects' },
  { id: 'waste', label: 'Waste Report', exportType: 'waste' },
  { id: 'low-stock', label: 'Low Stock', exportType: 'low-stock' },
];

function formatCurrency(n) {
  return `₹${Number(n || 0).toFixed(2)}`;
}

export default function Reports() {
  const [tab, setTab] = useState('summary');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        let res;
        if (tab === 'summary') res = await reportsAPI.summary();
        else if (tab === 'defects') res = await reportsAPI.defects();
        else if (tab === 'waste') res = await reportsAPI.waste();
        else res = await reportsAPI.lowStock();
        setData(res.data);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [tab]);

  const handleExport = async () => {
    const current = TABS.find((t) => t.id === tab);
    setExporting(true);
    try {
      await downloadFromAPI(
        () => reportsAPI.exportCSV(current.exportType),
        `${current.exportType}_report_${new Date().toISOString().slice(0, 10)}.csv`,
      );
    } finally {
      setExporting(false);
    }
  };

  const handleExportAll = async (type) => {
    setExporting(true);
    try {
      await downloadFromAPI(
        () => reportsAPI.exportCSV(type),
        `${type}_report_${new Date().toISOString().slice(0, 10)}.csv`,
      );
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports</h1>
          <p className="text-slate-500 mt-1">Defect, waste, stock summary — export to CSV</p>
        </div>
        <button type="button" onClick={handleExport} disabled={exporting} className="bg-green-600 hover:bg-green-700 text-white font-semibold px-5 py-2.5 rounded-lg disabled:opacity-50">
          {exporting ? 'Exporting...' : '📥 Export Current CSV'}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button key={t.id} type="button" onClick={() => setTab(t.id)} className={`px-4 py-2 rounded-lg text-sm font-medium ${tab === t.id ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
            {t.label}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2">
        <p className="text-sm text-slate-500 w-full">Quick export:</p>
        {['summary', 'defects', 'waste', 'low-stock', 'movements'].map((type) => (
          <button key={type} type="button" onClick={() => handleExportAll(type)} disabled={exporting} className="text-xs border px-3 py-1.5 rounded-lg hover:bg-slate-50 capitalize">
            {type.replace('-', ' ')} CSV
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-slate-500 py-12 text-center">Loading report...</div>
      ) : (
        <>
          {tab === 'summary' && data && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <Stat label="Total Products" value={data.total_products} />
                <Stat label="Stock Value" value={formatCurrency(data.total_stock_value)} />
                <Stat label="Low Stock" value={data.low_stock_count} alert={data.low_stock_count > 0} />
                <Stat label="Movements Today" value={data.movements_today} />
                <Stat label="Expiring Soon" value={data.expiring_soon_count} alert={data.expiring_soon_count > 0} />
                <Stat label="Pending Kitchen" value={data.pending_kitchen_orders} />
                <Stat label="Kitchen Consumption" value={data.today_kitchen_consumption} />
              </div>
              {data.movements_chart?.length > 0 && (
                <div className="bg-white rounded-xl border p-6">
                  <h3 className="font-semibold mb-3">Today&apos;s Movements by Type</h3>
                  <div className="flex flex-wrap gap-4">
                    {data.movements_chart.map((c) => (
                      <div key={c.type} className="text-center">
                        <p className="text-2xl font-bold">{c.count}</p>
                        <p className="text-xs text-slate-500">{c.type}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <MovementTable records={data.recent_movements} title="Recent Movements" />
            </div>
          )}

          {tab === 'defects' && data && (
            <div className="space-y-4">
              <div className="flex gap-6">
                <Stat label="Total Records" value={data.total_records} />
                <Stat label="Total Quantity" value={data.total_quantity} />
              </div>
              <MovementTable records={data.records} title="Defect Movements" />
            </div>
          )}

          {tab === 'waste' && data && (
            <div className="space-y-4">
              <div className="flex gap-6">
                <Stat label="Total Records" value={data.total_records} />
                <Stat label="Total Quantity" value={data.total_quantity} />
              </div>
              <MovementTable records={data.records} title="Waste Movements" />
            </div>
          )}

          {tab === 'low-stock' && data && (
            <div className="space-y-4">
              <Stat label="Low Stock Items" value={data.total_records} alert />
              <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
                    <tr>
                      <th className="px-4 py-3 text-left">Product</th>
                      <th className="px-4 py-3 text-left">SKU</th>
                      <th className="px-4 py-3 text-left">Category</th>
                      <th className="px-4 py-3 text-left">Stock</th>
                      <th className="px-4 py-3 text-left">Min</th>
                      <th className="px-4 py-3 text-left">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.records?.map((r) => (
                      <tr key={r.id} className="bg-red-50/30">
                        <td className="px-4 py-3 font-medium">{r.name}</td>
                        <td className="px-4 py-3 font-mono text-xs">{r.sku}</td>
                        <td className="px-4 py-3">{r.category_name}</td>
                        <td className="px-4 py-3 text-red-600 font-bold">{r.current_stock} {r.unit}</td>
                        <td className="px-4 py-3">{r.min_stock_level}</td>
                        <td className="px-4 py-3">{formatCurrency(r.stock_value)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function Stat({ label, value, alert }) {
  return (
    <div className={`rounded-xl border p-4 ${alert ? 'bg-red-50 border-red-200' : 'bg-white'}`}>
      <p className="text-xs text-slate-500 uppercase">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${alert ? 'text-red-600' : 'text-slate-900'}`}>{value}</p>
    </div>
  );
}

function MovementTable({ records, title }) {
  return (
    <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b"><h3 className="font-semibold">{title}</h3></div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
            <tr>
              <th className="px-4 py-3 text-left">Time</th>
              <th className="px-4 py-3 text-left">Product</th>
              <th className="px-4 py-3 text-left">Type</th>
              <th className="px-4 py-3 text-left">Qty</th>
              <th className="px-4 py-3 text-left">Reason</th>
              <th className="px-4 py-3 text-left">By</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {!records?.length ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">No records.</td></tr>
            ) : (
              records.map((m) => (
                <tr key={m.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 text-slate-500 whitespace-nowrap">{new Date(m.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-3 font-medium">{m.product_name}</td>
                  <td className="px-4 py-3">{m.movement_type}</td>
                  <td className="px-4 py-3">{m.quantity}</td>
                  <td className="px-4 py-3 max-w-xs truncate">{m.reason}</td>
                  <td className="px-4 py-3">{m.performed_by_name}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
