import { useEffect, useState } from 'react';
import { financialsAPI } from '../api/financials';
import { formatINR } from '../utils/currency';

export default function RevenueWidget() {
  const [data, setData] = useState(null);

  useEffect(() => {
    const load = () => {
      financialsAPI.widget().then(({ data: w }) => setData(w)).catch(() => {});
    };
    load();

    window.addEventListener('dashboard:refresh', load);
    return () => window.removeEventListener('dashboard:refresh', load);
  }, []);

  if (!data) return null;

  const total = data.cash_collection + data.card_collection + data.upi_collection || 1;
  const pct = (v) => Math.round((v / total) * 100);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <h3 className="text-sm font-medium text-slate-500">Today&apos;s Revenue</h3>
      <p className="text-2xl font-bold text-slate-900 mt-1">{formatINR(data.today_revenue)}</p>
      <p className={`text-sm mt-1 ${data.change_percent >= 0 ? 'text-green-600' : 'text-red-600'}`}>
        {data.change_percent >= 0 ? '↑' : '↓'} {Math.abs(data.change_percent)}% vs yesterday
      </p>
      <div className="mt-4 space-y-1 text-sm text-slate-600">
        <p>Orders: {data.total_orders}</p>
        <p>Profit: {formatINR(data.gross_profit)}</p>
        <p>Cash: {formatINR(data.cash_collection)} ({pct(data.cash_collection)}%)</p>
        <p>Card: {formatINR(data.card_collection)} ({pct(data.card_collection)}%)</p>
        <p>UPI: {formatINR(data.upi_collection)} ({pct(data.upi_collection)}%)</p>
      </div>
    </div>
  );
}

export function RevenueAlerts({ widget }) {
  if (!widget) return null;
  return (
    <div className="space-y-3">
      {widget.revenue_drop_alert && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-lg text-sm">
          ⚠️ Revenue is lower than yesterday. Yesterday: {formatINR(widget.yesterday_revenue)} | Today: {formatINR(widget.today_revenue)}
        </div>
      )}
      {widget.revenue_up_alert && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg text-sm">
          🎉 Great day! Revenue up vs yesterday. Yesterday: {formatINR(widget.yesterday_revenue)} | Today: {formatINR(widget.today_revenue)}
        </div>
      )}
      {widget.high_stock_cost_alert && (
        <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg text-sm">
          ⚠️ Stock costs are high today! Cost ratio: {widget.stock_cost_ratio_percent}% of revenue. Consider reviewing purchase quantities.
        </div>
      )}
    </div>
  );
}

export function useRevenueWidget() {
  const [widget, setWidget] = useState(null);

  useEffect(() => {
    const load = () => {
      financialsAPI.widget().then(({ data }) => setWidget(data)).catch(() => {});
    };
    load();

    window.addEventListener('dashboard:refresh', load);
    return () => window.removeEventListener('dashboard:refresh', load);
  }, []);

  return widget;
}
