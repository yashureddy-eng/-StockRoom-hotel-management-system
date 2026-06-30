import { useEffect, useMemo, useState } from 'react';
import api from '../api/axios';

const currencyFormatter = (value) =>
  Number(value || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });

const dateFormatter = (value) => {
  if (!value) return '—';
  try {
    return new Date(value).toLocaleDateString('en-IN');
  } catch {
    return value;
  }
};

export default function ManagerCosts() {
  const [stockExpenses, setStockExpenses] = useState([]);
  const [dailySummary, setDailySummary] = useState([]);
  const [summary, setSummary] = useState({ total_revenue: 0, total_stock_cost: 0, gross_profit: 0 });
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (startDate) params.start = startDate;
      if (endDate) params.end = endDate;
      const [expRes, summaryRes] = await Promise.all([
        api.get('/financials/stock-expenses/', { params }),
        api.get('/financials/daily-summary/', { params }),
      ]);
      const expData = Array.isArray(expRes.data) ? expRes.data : expRes.data.results || [];
      const summaryData = Array.isArray(summaryRes.data) ? summaryRes.data : summaryRes.data.results || [];

      const totalRevenue = summaryData.reduce((sum, item) => sum + Number(item.revenue || 0), 0);
      const totalStockCost = expData.reduce((sum, item) => sum + Number(item.stock_cost || item.cost || 0), 0);
      const grossProfit = summaryData.reduce((sum, item) => sum + Number(item.profit || 0), 0);

      setStockExpenses(expData);
      setDailySummary(summaryData);
      setSummary({ total_revenue: totalRevenue, total_stock_cost: totalStockCost, gross_profit: grossProfit });
    } catch (err) {
      setError('Failed to load cost data.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [startDate, endDate]);

  const foodCostPercentage = useMemo(() => {
    if (!summary.total_revenue) return 0;
    return (summary.total_stock_cost / summary.total_revenue) * 100;
  }, [summary]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Cost Breakdown</h1>
        <p className="text-slate-500 mt-1">View food cost percentage, revenue, profit and daily cost detail.</p>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.5fr_1fr]">
        <div className="rounded-3xl bg-slate-900 p-6 text-white shadow-sm">
          <p className="text-sm uppercase tracking-wide text-slate-300">Food Cost %</p>
          <p className="mt-4 text-4xl font-semibold">{foodCostPercentage.toFixed(1)}%</p>
          <p className="mt-2 text-sm text-slate-400">Based on total stock cost vs total revenue</p>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Total Revenue</p>
            <p className="mt-3 text-xl font-semibold text-slate-900">{currencyFormatter(summary.total_revenue)}</p>
          </div>
          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Total Stock Cost</p>
            <p className="mt-3 text-xl font-semibold text-slate-900">{currencyFormatter(summary.total_stock_cost)}</p>
          </div>
          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Gross Profit</p>
            <p className="mt-3 text-xl font-semibold text-slate-900">{currencyFormatter(summary.gross_profit)}</p>
          </div>
        </div>
      </div>

      <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Date range</h2>
            <p className="text-sm text-slate-500">Adjust the range to update summary cards and daily rows.</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Start date</span>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">End date</span>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm"
              />
            </label>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-3xl bg-red-50 border border-red-100 p-4 text-sm text-red-700">{error}</div>
      )}

      <div className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Revenue</th>
              <th className="px-4 py-3">Stock Cost</th>
              <th className="px-4 py-3">Food Cost %</th>
              <th className="px-4 py-3">Profit</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {loading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">Loading...</td>
              </tr>
            ) : dailySummary.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">No daily summary data available.</td>
              </tr>
            ) : (
              dailySummary.map((row) => {
                const revenue = Number(row.revenue || 0);
                const stockCost = Number(row.stock_cost || 0);
                const profit = Number(row.profit || revenue - stockCost);
                const costPct = revenue ? (stockCost / revenue) * 100 : 0;
                return (
                  <tr key={row.date || row.id} className="hover:bg-slate-50">
                    <td className="px-4 py-4 align-top text-slate-700">{dateFormatter(row.date || row.day || row.created)}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{currencyFormatter(revenue)}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{currencyFormatter(stockCost)}</td>
                    <td className="px-4 py-4 align-top text-slate-700">{costPct.toFixed(1)}%</td>
                    <td className="px-4 py-4 align-top text-slate-700">{currencyFormatter(profit)}</td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
