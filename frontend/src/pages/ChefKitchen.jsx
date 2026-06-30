import { useEffect, useState } from 'react';
import ordersAPI from '../api/orders';

const REJECT_REASONS = [
  'Ingredient unavailable',
  'Kitchen too busy',
  'Item discontinued today',
];

function timeAgo(dateStr) {
  if (!dateStr) return '';
  const mins = Math.floor((Date.now() - new Date(dateStr)) / 60000);
  return `${mins} min ago`;
}

function urgencyBorder(dateStr) {
  const mins = Math.floor((Date.now() - new Date(dateStr)) / 60000);
  if (mins < 10) return 'border-green-500';
  if (mins < 20) return 'border-yellow-500';
  return 'border-red-500';
}

function ItemGroup({ label, items }) {
  if (!items?.length) return null;
  return (
    <div className="mt-1">
      <p className="text-xs font-semibold text-slate-600">{label}</p>
      {items.map((item) => (
        <p key={item.id} className="text-sm pl-1">
          {item.is_veg ? '🟢' : '🔴'} {item.item_name} x{item.quantity}
          {item.is_ready && ' ✅'}
          {item.is_prepared && ' 📦'}
        </p>
      ))}
    </div>
  );
}

function OrderCard({ order, column, onAccept, onReject, onItemReady, onAllReady, onMarkPrepared, stockWarning }) {
  const refTime = column === 'preparing' ? order.accepted_at : order.created_at;
  const vegItems = order.veg_items || order.items?.filter((i) => i.is_veg && !i.is_beverage) || [];
  const nonvegItems = order.nonveg_items || order.items?.filter((i) => !i.is_veg) || [];

  return (
    <div className={`border-2 ${urgencyBorder(refTime)} rounded-lg p-3 bg-white shadow-sm`}>
      <div className="flex justify-between items-start">
        <p className="font-bold text-sm">{order.order_no}</p>
        <span className="text-xs text-slate-500">{timeAgo(refTime)}</span>
      </div>
      <p className="text-sm">Table {order.table_number}</p>
      <p className="text-xs text-slate-500">Waiter: {order.waiter_name}</p>
      {order.notes && <p className="text-xs text-amber-700 mt-1">Note: {order.notes}</p>}
      <hr className="my-2" />
      <ItemGroup label="🔴 Non-Veg" items={nonvegItems} />
      <ItemGroup label="🟢 Veg" items={vegItems} />
      <div className="mt-3 flex flex-col gap-1">
        {column === 'new' && (
          <>
            <button type="button" onClick={() => onAccept(order.id)} className="py-1.5 bg-green-600 text-white rounded text-xs font-medium">
              ✅ ACCEPT
            </button>
            <button type="button" onClick={() => onReject(order)} className="py-1.5 bg-red-100 text-red-700 rounded text-xs">
              ❌ REJECT
            </button>
          </>
        )}
        {column === 'preparing' && (
          <>
            {order.items?.map((item) => (
              <div key={item.id} className="space-y-1">
                {!item.is_prepared && item.menu_item_id && (
                  <button
                    type="button"
                    onClick={() => onMarkPrepared(order.id, item.id)}
                    className="w-full py-1.5 bg-purple-600 text-white rounded text-xs font-medium"
                  >
                    📦 Mark Prepared: {item.item_name}
                  </button>
                )}
                {item.is_prepared && !item.is_ready && (
                  <button
                    type="button"
                    onClick={() => onItemReady(order.id, item.id)}
                    className="py-1 bg-amber-100 text-amber-800 rounded text-xs w-full"
                  >
                    🍽️ Done: {item.item_name}
                  </button>
                )}
              </div>
            ))}
            <button type="button" onClick={() => onAllReady(order.id)} className="py-1.5 bg-green-600 text-white rounded text-xs font-medium mt-1 w-full">
              ✅ ALL READY
            </button>
          </>
        )}
        {column === 'ready' && (
          <p className="text-xs text-green-600 font-medium">📢 Waiter notified — ready for pickup!</p>
        )}
      </div>
    </div>
  );
}

export default function ChefKitchen() {
  const [data, setData] = useState({ new: [], preparing: [], ready: [], counts: {} });
  const [menu, setMenu] = useState([]);
  const [rejectModal, setRejectModal] = useState(null);
  const [customReason, setCustomReason] = useState('');
  const [showMenuPanel, setShowMenuPanel] = useState(false);
  const [stockWarning, setStockWarning] = useState('');

  const load = async () => {
    const [{ data: kitchen }, { data: menuData }] = await Promise.all([
      ordersAPI.getKitchen(),
      ordersAPI.getMenu(),
    ]);
    setData(kitchen);
    const all = [];
    const collect = (items) => items?.forEach((i) => all.push(i));
    Object.values(menuData.veg || {}).forEach(collect);
    Object.values(menuData.non_veg || {}).forEach(collect);
    Object.values(menuData.beverages || {}).forEach(collect);
    collect(menuData.todays_special);
    collect(menuData.kids_menu);
    setMenu(all);
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, []);

  const handleAccept = async (id) => {
    await ordersAPI.kitchenAction(id, 'accept');
    load();
  };

  const handleReject = async (reason) => {
    await ordersAPI.kitchenAction(rejectModal.id, 'reject', { reason });
    setRejectModal(null);
    setCustomReason('');
    load();
  };

  const handleItemReady = async (orderId, itemId) => {
    await ordersAPI.kitchenAction(orderId, 'item-ready', { item_id: itemId });
    load();
  };

  const handleAllReady = async (id) => {
    await ordersAPI.kitchenAction(id, 'ready');
    load();
  };

  const handleMarkPrepared = async (orderId, itemId) => {
    setStockWarning('');
    try {
      await ordersAPI.kitchenAction(orderId, 'mark-prepared', { item_id: itemId });
      load();
    } catch (err) {
      const data = err.response?.data;
      if (data?.shortages?.length) {
        setStockWarning(
          data.shortages.map((s) => `${s.ingredient}: need ${s.needed} ${s.unit}, have ${s.available}`).join(' · ')
        );
      } else {
        setStockWarning(data?.detail || 'Could not mark as prepared.');
      }
    }
  };

  const toggleUnavailable = async (item) => {
    await ordersAPI.markUnavailable(item.id, !item.unavailable_today);
    load();
  };

  const columns = [
    { key: 'new', title: '⏳ NEW ORDER', items: data.new },
    { key: 'preparing', title: '🔥 PREPARING', items: data.preparing },
    { key: 'ready', title: '✅ READY', items: data.ready },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h1 className="text-2xl font-bold">👨‍🍳 KITCHEN DISPLAY</h1>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setShowMenuPanel(!showMenuPanel)}
            className="px-3 py-1.5 border rounded-lg text-sm bg-white"
          >
            📋 Daily Menu
          </button>
          <span className="text-sm text-slate-500 self-center">🕐 Live (10s)</span>
        </div>
      </div>
      <p className="text-sm font-medium">
        New: {data.counts?.new || 0} | Preparing: {data.counts?.preparing || 0} | Ready: {data.counts?.ready || 0}
      </p>

      {stockWarning && (
        <div className="bg-red-50 border border-red-300 text-red-800 p-4 rounded-xl text-sm">
          ⚠️ Insufficient stock — {stockWarning}
        </div>
      )}

      {showMenuPanel && (
        <div className="bg-white border rounded-xl p-4 max-h-48 overflow-y-auto">
          <h3 className="font-semibold text-sm mb-2">Mark Unavailable Today</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {menu.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => toggleUnavailable(item)}
                className={`text-left text-xs p-2 rounded border ${
                  item.unavailable_today ? 'bg-red-50 border-red-300' : 'bg-slate-50'
                }`}
              >
                {item.name}
                {item.unavailable_today && ' — OFF'}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {columns.map((col) => (
          <div key={col.key} className="bg-slate-100 rounded-xl p-3 min-h-[400px]">
            <h2 className="font-bold text-sm mb-3 text-center">{col.title}</h2>
            <div className="space-y-3">
              {col.items?.length === 0 ? (
                <p className="text-slate-400 text-sm text-center">No orders</p>
              ) : (
                col.items.map((order) => (
                  <OrderCard
                    key={order.id}
                    order={order}
                    column={col.key}
                    onAccept={handleAccept}
                    onReject={setRejectModal}
                    onItemReady={handleItemReady}
                    onAllReady={handleAllReady}
                    onMarkPrepared={handleMarkPrepared}
                    stockWarning={stockWarning}
                  />
                ))
              )}
            </div>
          </div>
        ))}
      </div>

      {rejectModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 max-w-sm w-full mx-4 space-y-3">
            <h3 className="font-bold">Reject Order {rejectModal.order_no}</h3>
            {REJECT_REASONS.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => handleReject(r)}
                className="w-full text-left px-3 py-2 border rounded hover:bg-slate-50 text-sm"
              >
                {r}
              </button>
            ))}
            <input
              type="text"
              placeholder="Other reason..."
              value={customReason}
              onChange={(e) => setCustomReason(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={() => customReason && handleReject(customReason)}
              className="w-full py-2 bg-red-600 text-white rounded text-sm"
            >
              Reject with custom reason
            </button>
            <button type="button" onClick={() => setRejectModal(null)} className="w-full py-2 border rounded text-sm">
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
