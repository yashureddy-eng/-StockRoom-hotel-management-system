import { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { productsAPI, reportsAPI, stockAPI } from '../api/index';
import ordersAPI from '../api/orders';
import StatCard from '../components/StatCard';
import RevenueWidget, { RevenueAlerts, useRevenueWidget } from '../components/RevenueWidget';

const MOVEMENT_TYPES = ['IN', 'OUT', 'DEFECT', 'WASTE', 'ADJUST'];
const CHART_COLORS = {
  IN: '#10b981',
  OUT: '#3b82f6',
  DEFECT: '#f59e0b',
  WASTE: '#ef4444',
  ADJUST: '#8b5cf6',
};

function formatCurrency(value) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(Number(value) || 0);
}

function isToday(timestamp) {
  const date = new Date(timestamp);
  const today = new Date();
  return (
    date.getFullYear() === today.getFullYear() &&
    date.getMonth() === today.getMonth() &&
    date.getDate() === today.getDate()
  );
}

function buildChartData(movements) {
  const counts = Object.fromEntries(MOVEMENT_TYPES.map((t) => [t, 0]));
  movements.filter((m) => isToday(m.timestamp)).forEach((m) => {
    if (counts[m.movement_type] !== undefined) {
      counts[m.movement_type] += 1;
    }
  });
  return MOVEMENT_TYPES.map((type) => ({ type, count: counts[type] }));
}

async function fetchStaffDashboard() {
  const [productsRes, lowStockRes, movementsRes] = await Promise.all([
    productsAPI.list(),
    stockAPI.lowAlert(),
    stockAPI.movements(),
  ]);

  const products = productsRes.data;
  const lowStock = lowStockRes.data;
  const movements = movementsRes.data;

  const totalStockValue = products.reduce(
    (sum, p) => sum + Number(p.stock_value ?? p.current_stock * (p.unit_cost || p.price)),
    0,
  );

  const todayMovements = movements.filter((m) => isToday(m.timestamp));

  return {
    total_products: products.length,
    total_stock_value: totalStockValue.toFixed(2),
    low_stock_count: lowStock.length,
    movements_today: todayMovements.length,
    movements_chart: buildChartData(movements),
    recent_movements: movements.slice(0, 10),
    low_stock_items: lowStock.slice(0, 5),
  };
}

export default function Dashboard() {
  const { user, isStaff, role, isAdmin, isManager } = useAuth();
  const revenueWidget = useRevenueWidget();
  const showFinancial = isAdmin || isManager;
  const [data, setData] = useState(null);
  const [managerExtras, setManagerExtras] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (isStaff) {
        const staffData = await fetchStaffDashboard();
        setData(staffData);
      } else if (role === 'manager' || role === 'admin') {
        const [{ data: summary }, lowStockRes, extrasRes] = await Promise.all([
          reportsAPI.summary(),
          stockAPI.lowAlert(),
          ordersAPI.managerExtras(),
        ]);
        setData({
          ...summary,
          low_stock_items: lowStockRes.data.slice(0, 5),
        });
        setManagerExtras(extrasRes.data);
      }
    } catch {
      setError('Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  }, [isStaff, role]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    const handleDashboardRefresh = () => {
      loadDashboard();
    };

    window.addEventListener('dashboard:refresh', handleDashboardRefresh);
    return () => window.removeEventListener('dashboard:refresh', handleDashboardRefresh);
  }, [loadDashboard]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-slate-500">Loading dashboard...</div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
        {error || 'No data available.'}
      </div>
    );
  }

  const chartData = data.movements_chart?.length
    ? data.movements_chart
    : MOVEMENT_TYPES.map((type) => ({ type, count: 0 }));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-slate-500 mt-1">Welcome back, {user?.username}</p>
      </div>

      {showFinancial && <RevenueAlerts widget={revenueWidget} />}

      {managerExtras && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900 mb-3">⭐ Today&apos;s Reviews</h2>
            <p className="text-2xl font-bold text-amber-500">
              Avg Rating: {managerExtras.reviews?.avg_overall} ⭐
            </p>
            <p className="text-sm text-slate-600 mt-1">
              Food: {managerExtras.reviews?.avg_food} | Service: {managerExtras.reviews?.avg_service}
            </p>
            <p className="text-sm text-slate-500 mt-1">Total Reviews: {managerExtras.reviews?.total}</p>
            <div className="flex gap-3 mt-3 text-lg">
              {Object.entries(managerExtras.reviews?.emoji_counts || {}).map(([emoji, count]) => (
                <span key={emoji} className="text-sm">{emoji}x{count}</span>
              ))}
            </div>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900 mb-3">🏆 Best Selling Today</h2>
            {managerExtras.best_selling?.length === 0 ? (
              <p className="text-slate-500 text-sm">No sales yet today.</p>
            ) : (
              <ol className="space-y-2">
                {managerExtras.best_selling.map((item, i) => (
                  <li key={item.item_name} className="flex justify-between text-sm">
                    <span>{i + 1}. {item.item_name} x{item.qty}</span>
                    <span className="font-medium">₹{Number(item.revenue).toFixed(0)}</span>
                  </li>
                ))}
              </ol>
            )}
          </div>
          {managerExtras.waiter_performance?.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm md:col-span-2">
              <h2 className="text-lg font-semibold text-slate-900 mb-3">👨‍🍳 Waiter Performance Today</h2>
              <table className="w-full text-sm">
                <thead className="text-slate-500 text-xs uppercase">
                  <tr>
                    <th className="text-left py-2">Waiter</th>
                    <th className="text-left py-2">Orders</th>
                    <th className="text-left py-2">Revenue</th>
                    <th className="text-left py-2">Avg Bill</th>
                    <th className="text-left py-2">Rating</th>
                  </tr>
                </thead>
                <tbody>
                  {managerExtras.waiter_performance.map((w) => (
                    <tr key={w.waiter__username} className="border-t">
                      <td className="py-2">{w.waiter__first_name || w.waiter__username}</td>
                      <td className="py-2">{w.orders}</td>
                      <td className="py-2">₹{Number(w.revenue || 0).toFixed(0)}</td>
                      <td className="py-2">₹{Number(w.avg_bill || 0).toFixed(0)}</td>
                      <td className="py-2">{w.avg_rating ? `${w.avg_rating} ⭐` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <div className={`grid grid-cols-1 gap-6 ${showFinancial ? 'xl:grid-cols-4' : ''}`}>
        <div className={showFinancial ? 'xl:col-span-3 space-y-8' : 'space-y-8'}>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-6">
        <StatCard
          title="Total Products"
          value={data.total_products}
          subtitle="Active inventory items"
          accent="blue"
          icon={<span className="text-xl font-bold">P</span>}
        />
        <StatCard
          title="Total Stock Value"
          value={formatCurrency(data.total_stock_value)}
          subtitle="Current inventory worth"
          accent="green"
          icon={<span className="text-xl font-bold">$</span>}
        />
        <StatCard
          title="Low Stock Alerts"
          value={data.low_stock_count}
          subtitle="At or below reorder point"
          accent={data.low_stock_count > 0 ? 'red' : 'amber'}
          icon={<span className="text-xl font-bold">!</span>}
        />
        <StatCard
          title="Movements Today"
          value={data.movements_today}
          subtitle="Stock transactions today"
          accent="amber"
          icon={<span className="text-xl font-bold">↕</span>}
        />
        {data.expiring_soon_count !== undefined && (
          <StatCard
            title="Expiring Soon"
            value={data.expiring_soon_count}
            subtitle="Within next 3 days"
            accent={data.expiring_soon_count > 0 ? 'red' : 'blue'}
            icon={<span className="text-xl font-bold">⏱</span>}
          />
        )}
        {data.pending_kitchen_orders !== undefined && (
          <StatCard
            title="Pending Kitchen Orders"
            value={data.pending_kitchen_orders}
            subtitle="Awaiting chef approval"
            accent={data.pending_kitchen_orders > 0 ? 'amber' : 'green'}
            icon={<span className="text-xl font-bold">🍳</span>}
          />
        )}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            Today&apos;s Movements by Type
          </h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="type" tick={{ fill: '#64748b', fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#fff',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                }}
              />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {chartData.map((entry) => (
                  <Cell key={entry.type} fill={CHART_COLORS[entry.type] || '#94a3b8'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Low Stock Alerts</h2>
          {data.low_stock_items?.length === 0 ? (
            <p className="text-slate-500 text-sm">All products are above reorder level.</p>
          ) : (
            <ul className="space-y-3">
              {data.low_stock_items?.map((item) => (
                <li
                  key={item.id}
                  className="flex items-center justify-between p-3 bg-red-50 border border-red-100 rounded-lg"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-900">{item.name}</p>
                    <p className="text-xs text-slate-500">{item.sku}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-red-600">{item.current_stock}</p>
                    <p className="text-xs text-slate-400">min {item.min_stock_level}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-lg font-semibold text-slate-900">Recent Movements</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-6 py-3 text-left">Product</th>
                <th className="px-6 py-3 text-left">Type</th>
                <th className="px-6 py-3 text-left">Qty</th>
                <th className="px-6 py-3 text-left">Reference</th>
                <th className="px-6 py-3 text-left">By</th>
                <th className="px-6 py-3 text-left">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.recent_movements?.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-slate-400">
                    No movements recorded yet.
                  </td>
                </tr>
              ) : (
                data.recent_movements?.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-medium text-slate-900">
                      {m.product_name}
                    </td>
                    <td className="px-6 py-3">
                      <span
                        className="inline-flex px-2 py-0.5 rounded text-xs font-semibold"
                        style={{
                          backgroundColor: `${CHART_COLORS[m.movement_type]}20`,
                          color: CHART_COLORS[m.movement_type],
                        }}
                      >
                        {m.movement_type}
                      </span>
                    </td>
                    <td className="px-6 py-3 text-slate-700">{m.quantity}</td>
                    <td className="px-6 py-3 text-slate-500">{m.reference_no || '—'}</td>
                    <td className="px-6 py-3 text-slate-500">{m.performed_by_name}</td>
                    <td className="px-6 py-3 text-slate-500">
                      {new Date(m.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
        </div>
        {showFinancial && (
          <div className="xl:col-span-1">
            <RevenueWidget />
          </div>
        )}
      </div>
    </div>
  );
}
