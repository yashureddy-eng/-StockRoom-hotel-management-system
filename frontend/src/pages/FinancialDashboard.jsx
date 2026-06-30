import { useEffect, useState } from 'react';
import {
  Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line,
  Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { financialsAPI } from '../api/financials';
import { formatINR, downloadBlob } from '../utils/currency';
import StatCard from '../components/StatCard';

const PIE_COLORS = ['#3b82f6', '#10b981', '#f59e0b'];

export default function FinancialDashboard() {
  const { isAdmin } = useAuth();
  const [period, setPeriod] = useState('today');
  const [chartMode, setChartMode] = useState('daily');
  const [today, setToday] = useState(null);
  const [chart, setChart] = useState(null);
  const [summary, setSummary] = useState(null);
  const [payments, setPayments] = useState(null);
  const [topItems, setTopItems] = useState([]);
  const [stockPaid, setStockPaid] = useState(null);
  const [staffPerf, setStaffPerf] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadChart = async (mode) => {
    if (mode === 'weekly') return (await financialsAPI.revenueWeekly()).data;
    if (mode === 'monthly') return (await financialsAPI.revenueMonthly()).data;
    return (await financialsAPI.revenueDaily()).data;
  };

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [todayRes, chartRes, summaryRes, payRes, itemsRes, stockRes] = await Promise.all([
          financialsAPI.today(),
          loadChart(chartMode),
          financialsAPI.summary(period),
          financialsAPI.paymentBreakdown(period === 'today' ? 'today' : period),
          financialsAPI.topItems(period === 'today' ? 'today' : period),
          financialsAPI.stockPaid(),
        ]);
        setToday(todayRes.data);
        setChart(chartRes);
        setSummary(summaryRes.data);
        setPayments(payRes.data);
        setTopItems(itemsRes.data);
        setStockPaid(stockRes.data);
        if (isAdmin) {
          const staffRes = await financialsAPI.staffPerformance(period === 'today' ? 'month' : period);
          setStaffPerf(staffRes.data);
        }
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [period, chartMode, isAdmin]);

  const chartRows = chart?.labels?.map((label, i) => ({
    label,
    revenue: chart.revenue[i],
    expenses: chart.expenses[i],
    profit: chart.profit[i],
  })) || [];

  const pieData = payments ? [
    { name: 'Cash', value: payments.cash.amount, percent: payments.cash.percent },
    { name: 'Card', value: payments.card.amount, percent: payments.card.percent },
    { name: 'UPI', value: payments.upi.amount, percent: payments.upi.percent },
  ] : [];

  const handleExportCSV = async (type) => {
    const { data } = await financialsAPI.exportCSV(type);
    downloadBlob(data, `financial_${type}.csv`);
  };

  const handleExportPDF = async () => {
    const { data } = await financialsAPI.exportPDF();
    downloadBlob(data, 'financial_report.pdf');
  };

  if (loading) return <div className="text-slate-500">Loading financial dashboard...</div>;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Financial Dashboard</h1>
          <p className="text-slate-500 mt-1">Revenue, expenses & profit tracking</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => handleExportCSV('today')} className="px-4 py-2 bg-slate-100 rounded-lg text-sm">Export Today CSV</button>
          <button onClick={() => handleExportCSV('month')} className="px-4 py-2 bg-slate-100 rounded-lg text-sm">Export Month CSV</button>
          {isAdmin && (
            <button onClick={handleExportPDF} className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm">Export PDF</button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-6">
        <StatCard title="Revenue" value={formatINR(today?.total_revenue)} subtitle="Today" accent="green" icon={<span>💰</span>} />
        <StatCard title="Expenses" value={formatINR(today?.total_stock_cost)} subtitle="Stock Cost" accent="red" icon={<span>🛒</span>} />
        <StatCard title="Profit" value={formatINR(today?.gross_profit)} subtitle={`${today?.profit_margin_percent}% margin`} accent="blue" icon={<span>📈</span>} />
        <StatCard title="Orders" value={today?.total_orders} subtitle={`Avg ${formatINR(today?.avg_order_value)}`} accent="amber" icon={<span>🧾</span>} />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex flex-wrap justify-between gap-4 mb-4">
          <h2 className="text-lg font-semibold">Revenue vs Expenses</h2>
          <div className="flex gap-2">
            {['daily', 'weekly', 'monthly'].map((m) => (
              <button key={m} onClick={() => setChartMode(m)} className={`px-3 py-1 rounded-lg text-sm capitalize ${chartMode === m ? 'bg-blue-600 text-white' : 'bg-slate-100'}`}>{m}</button>
            ))}
          </div>
        </div>
        <ResponsiveContainer width="100%" height={320}>
          <ComposedChart data={chartRows}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="label" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip formatter={(v) => formatINR(v)} />
            <Legend />
            <Bar dataKey="revenue" fill="#3b82f6" name="Revenue" radius={[4, 4, 0, 0]} />
            <Bar dataKey="expenses" fill="#ef4444" name="Expenses" radius={[4, 4, 0, 0]} />
            <Line type="monotone" dataKey="profit" stroke="#10b981" strokeWidth={2} name="Profit" />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-lg font-semibold mb-4">Payment Method Breakdown</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label={({ name, percent }) => `${name} ${percent}%`}>
                {pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i]} />)}
              </Pie>
              <Tooltip formatter={(v) => formatINR(v)} />
            </PieChart>
          </ResponsiveContainer>
          <div className="space-y-1 text-sm mt-2">
            {pieData.map((p, i) => (
              <p key={p.name}>💵 {p.name}: {formatINR(p.value)} ({p.percent}%)</p>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-lg font-semibold mb-4">Period Summary</h2>
          <select value={period} onChange={(e) => setPeriod(e.target.value)} className="border rounded-lg px-3 py-2 mb-4">
            <option value="today">Today</option>
            <option value="week">This Week</option>
            <option value="month">This Month</option>
            <option value="year">This Year</option>
          </select>
          {summary && (
            <div className="space-y-2 text-sm bg-slate-50 p-4 rounded-lg">
              <p><strong>Period:</strong> {summary.period}</p>
              <p><strong>Total Revenue:</strong> {formatINR(summary.total_revenue)}</p>
              <p><strong>Total Expenses:</strong> {formatINR(summary.total_expenses)}</p>
              <p><strong>Gross Profit:</strong> {formatINR(summary.gross_profit)}</p>
              <p><strong>Profit Margin:</strong> {summary.profit_margin}%</p>
              <p><strong>Total Orders:</strong> {summary.total_orders}</p>
              <p><strong>Avg Daily Revenue:</strong> {formatINR(summary.avg_daily_revenue)}</p>
            </div>
          )}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b"><h2 className="text-lg font-semibold">Top 10 Best Selling Items</h2></div>
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
            <tr>
              <th className="px-6 py-3 text-left">Rank</th>
              <th className="px-6 py-3 text-left">Item</th>
              <th className="px-6 py-3 text-left">Orders</th>
              <th className="px-6 py-3 text-left">Revenue</th>
              <th className="px-6 py-3 text-left">% of Total</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {topItems.map((item) => (
              <tr key={item.rank}>
                <td className="px-6 py-3">{item.rank}</td>
                <td className="px-6 py-3 font-medium">{item.item}</td>
                <td className="px-6 py-3">{item.orders}</td>
                <td className="px-6 py-3">{formatINR(item.revenue)}</td>
                <td className="px-6 py-3">{item.percent_of_total}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b flex justify-between">
          <h2 className="text-lg font-semibold">Stock Purchase History</h2>
          <div className="text-sm text-slate-500">
            Today: {formatINR(stockPaid?.today)} | Week: {formatINR(stockPaid?.this_week)} | Month: {formatINR(stockPaid?.this_month)}
          </div>
        </div>
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
            <tr>
              <th className="px-6 py-3 text-left">Date</th>
              <th className="px-6 py-3 text-left">Product</th>
              <th className="px-6 py-3 text-left">Qty</th>
              <th className="px-6 py-3 text-left">Cost</th>
              <th className="px-6 py-3 text-left">By</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {stockPaid?.recent_purchases?.map((p, i) => (
              <tr key={i}>
                <td className="px-6 py-3">{p.date}</td>
                <td className="px-6 py-3">{p.product}</td>
                <td className="px-6 py-3">{p.quantity}</td>
                <td className="px-6 py-3">{formatINR(p.cost)}</td>
                <td className="px-6 py-3">{p.purchased_by}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {isAdmin && (
        <>
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-lg font-semibold mb-4">Year Overview (12 Months)</h2>
            <ResponsiveContainer width="100%" height={300}>
              <ComposedChart data={chartMode === 'monthly' ? chartRows : chartRows.slice(-12)}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v) => formatINR(v)} />
                <Legend />
                <Line type="monotone" dataKey="revenue" stroke="#3b82f6" name="Revenue" />
                <Line type="monotone" dataKey="expenses" stroke="#ef4444" name="Expenses" />
                <Line type="monotone" dataKey="profit" stroke="#10b981" name="Profit" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b"><h2 className="text-lg font-semibold">Staff Performance</h2></div>
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
                <tr>
                  <th className="px-6 py-3 text-left">Waiter</th>
                  <th className="px-6 py-3 text-left">Orders</th>
                  <th className="px-6 py-3 text-left">Revenue</th>
                  <th className="px-6 py-3 text-left">Avg Bill</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {staffPerf.map((s) => (
                  <tr key={s.waiter}>
                    <td className="px-6 py-3 font-medium">{s.waiter}</td>
                    <td className="px-6 py-3">{s.orders_taken}</td>
                    <td className="px-6 py-3">{formatINR(s.revenue_generated)}</td>
                    <td className="px-6 py-3">{formatINR(s.avg_bill)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
