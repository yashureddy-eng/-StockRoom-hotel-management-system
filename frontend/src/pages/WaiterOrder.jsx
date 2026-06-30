import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import ordersAPI from '../api/orders';

function formatRupee(n) {
  return `₹${Number(n).toFixed(0)}`;
}

const SPICE_LABELS = { mild: 'Mild', medium: 'Medium', spicy: 'Spicy', extra_spicy: 'Extra Spicy' };

function StockBadge({ item }) {
  if (item.stock_status === 'UNAVAILABLE_TODAY') {
    return <span className="text-slate-500 text-xs font-semibold">Not available today</span>;
  }
  if (!item.is_available) {
    return <span className="text-red-600 text-xs font-semibold">❌ Not Available</span>;
  }
  if (item.servings_available <= 3) {
    return <span className="text-orange-600 text-xs font-semibold">⚠️ Only {item.servings_available} left!</span>;
  }
  return <span className="text-green-600 text-xs">✅ Available ({item.servings_available} left)</span>;
}

function MenuCard({ item, onAdd, disabled }) {
  return (
    <div className="border border-slate-200 rounded-lg p-3 bg-white">
      <div className="flex justify-between items-start gap-2">
        <div>
          <p className="font-medium text-slate-900">
            {item.is_veg ? '🟢' : '🔴'} {item.name}
          </p>
          <p className="text-sm text-slate-500">
            {SPICE_LABELS[item.spice_level] || item.spice_level} | {item.prep_time}
          </p>
          <StockBadge item={item} />
        </div>
        <p className="font-bold text-slate-900">{formatRupee(item.price)}</p>
      </div>
      <div className="mt-2 flex justify-end">
        {disabled ? (
          <span className="text-xs text-slate-400">Cannot Order</span>
        ) : (
          <button
            type="button"
            onClick={() => onAdd(item)}
            className="px-3 py-1 rounded bg-blue-600 text-white text-sm hover:bg-blue-700"
          >
            + ADD
          </button>
        )}
      </div>
    </div>
  );
}

function flattenMenu(menu) {
  const all = [];
  const push = (items) => items?.forEach((i) => all.push(i));
  if (!menu) return all;
  Object.values(menu.veg || {}).forEach(push);
  Object.values(menu.non_veg || {}).forEach(push);
  Object.values(menu.beverages || {}).forEach(push);
  push(menu.todays_special);
  push(menu.kids_menu);
  return all;
}

export default function WaiterOrder() {
  const { tableId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [menu, setMenu] = useState(null);
  const [order, setOrder] = useState(null);
  const [covers, setCovers] = useState(2);
  const [notes, setNotes] = useState('');
  const [search, setSearch] = useState('');
  const [vegFilter, setVegFilter] = useState('all');
  const [catFilter, setCatFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const loadMenu = useCallback(async () => {
    const { data } = await ordersAPI.getMenu();
    setMenu(data);
  }, []);

  const loadOrder = useCallback(async (orderId) => {
    if (!orderId) return;
    const { data } = await ordersAPI.getOrder(orderId);
    setOrder(data);
    setCovers(data.covers);
    setNotes(data.notes || '');
  }, []);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      await loadMenu();
      const existingId = searchParams.get('order');
      if (existingId) {
        await loadOrder(existingId);
      } else {
        const { data: tables } = await ordersAPI.getTables();
        const table = tables.find((t) => t.id === Number(tableId));
        if (table?.active_order_id) {
          await loadOrder(table.active_order_id);
        }
      }
      setLoading(false);
    };
    init();
  }, [tableId, searchParams, loadMenu, loadOrder]);

  const allItems = useMemo(() => flattenMenu(menu), [menu]);

  const filteredMenu = useMemo(() => {
    return allItems.filter((item) => {
      if (search && !item.name.toLowerCase().includes(search.toLowerCase())) return false;
      if (vegFilter === 'veg' && !item.is_veg) return false;
      if (vegFilter === 'nonveg' && item.is_veg) return false;
      if (catFilter === 'starters' && !item.category?.includes('starter')) return false;
      if (catFilter === 'main' && !item.category?.includes('main')) return false;
      if (catFilter === 'drinks' && !['hot_drinks', 'cold_drinks', 'juices'].includes(item.category)) return false;
      return true;
    });
  }, [allItems, search, vegFilter, catFilter]);

  const grouped = useMemo(() => {
    const sections = {};
    const labels = {
      todays_special: "⭐ TODAY'S SPECIAL",
      veg_starter: '🟢 VEG STARTERS',
      nonveg_starter: '🔴 NON-VEG STARTERS',
      veg_main: '🟢 VEG MAIN COURSE',
      nonveg_main: '🔴 NON-VEG MAIN COURSE',
      veg_rice: '🍚 RICE & BREAD',
      nonveg_rice: '🍚 RICE & BREAD',
      veg_dessert: '🍮 DESSERTS',
      hot_drinks: '☕ HOT DRINKS',
      cold_drinks: '🥤 COLD DRINKS',
      juices: '🍹 JUICES',
      kids_menu: '👶 KIDS MENU',
    };
    filteredMenu.forEach((item) => {
      const key = item.category || 'other';
      if (!sections[key]) sections[key] = { label: labels[key] || key, items: [] };
      sections[key].items.push(item);
    });
    return Object.values(sections);
  }, [filteredMenu]);

  const ensureOrder = async () => {
    if (order) return order;
    const { data } = await ordersAPI.createOrder({
      table_id: Number(tableId),
      covers,
      notes,
      items: [],
    });
    setOrder(data);
    return data;
  };

  const handleAdd = async (item) => {
    if (!item.is_available) return;
    const stock = await ordersAPI.checkStock(item.id, 1);
    if (!stock.data.available) {
      alert(stock.data.message);
      return;
    }
    const current = await ensureOrder();
    if (!current.can_edit) {
      alert('Cannot edit after chef accepted.');
      return;
    }
    const { data } = await ordersAPI.addItem(current.id, item.id, 1);
    setOrder(data);
  };

  const updateQty = async (itemId, qty) => {
    if (!order?.can_edit) return;
    const { data } = await ordersAPI.updateItem(order.id, itemId, qty);
    setOrder(data);
  };

  const removeItem = async (itemId) => {
    if (!order?.can_edit) return;
    const { data } = await ordersAPI.removeItem(order.id, itemId);
    setOrder(data);
  };

  const clearAll = async () => {
    if (!order?.can_edit) return;
    const { data } = await ordersAPI.clearItems(order.id);
    setOrder(data);
  };

  const sendToKitchen = async () => {
    if (!order?.items?.length) return;
    setSending(true);
    try {
      const { data } = await ordersAPI.sendToKitchen(order.id, { covers, notes });
      setOrder(data);
      const est = data.estimated_prep_minutes;
      alert(`Order sent! ⏱️ Estimated time: ${est}-${est + 5} minutes`);
      navigate('/waiter/orders');
    } finally {
      setSending(false);
    }
  };

  const handleCancel = async () => {
    if (!order || !window.confirm('Cancel this order?')) return;
    await ordersAPI.cancelOrder(order.id);
    navigate('/waiter/tables');
  };

  const subtotal = order?.items?.reduce((s, i) => s + Number(i.line_total), 0) || 0;
  const itemCount = order?.items?.reduce((s, i) => s + i.quantity, 0) || 0;

  if (loading) return <div className="text-slate-500">Loading menu...</div>;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Table {order?.table_number || tableId} — Order</h1>
        <button type="button" onClick={() => navigate('/waiter/tables')} className="text-blue-600 text-sm">
          ← Back to Tables
        </button>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-4 max-h-[80vh] overflow-y-auto">
          <input
            type="search"
            placeholder="🔍 Search items..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full px-3 py-2 border rounded-lg"
          />
          <div className="flex flex-wrap gap-2">
            {['all', 'veg', 'nonveg'].map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setVegFilter(f)}
                className={`px-3 py-1 rounded-full text-xs font-medium ${
                  vegFilter === f ? 'bg-blue-600 text-white' : 'bg-white border'
                }`}
              >
                {f === 'all' ? 'All' : f === 'veg' ? '🟢 Veg' : '🔴 NonVeg'}
              </button>
            ))}
            {['all', 'starters', 'main', 'drinks'].map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setCatFilter(f)}
                className={`px-3 py-1 rounded-full text-xs font-medium capitalize ${
                  catFilter === f ? 'bg-slate-800 text-white' : 'bg-white border'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
          {grouped.map((section) => (
            <div key={section.label}>
              <h3 className="font-bold text-sm text-slate-700 mb-2">{section.label}</h3>
              <div className="space-y-2">
                {section.items.map((item) => (
                  <MenuCard
                    key={item.id}
                    item={item}
                    onAdd={handleAdd}
                    disabled={!item.is_available || (order && !order.can_edit)}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm h-fit sticky top-4">
          <h2 className="font-bold text-lg">📋 Table {order?.table_number || tableId} Order</h2>
          <div className="mt-3 space-y-2">
            <label className="text-sm text-slate-600">
              Customer:
              <select
                value={covers}
                onChange={(e) => setCovers(Number(e.target.value))}
                className="ml-2 border rounded px-2 py-1"
                disabled={order && !order.can_edit}
              >
                {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
                  <option key={n} value={n}>{n} persons</option>
                ))}
              </select>
            </label>
            <input
              type="text"
              placeholder="Special note..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
              disabled={order && !order.can_edit}
            />
          </div>
          <hr className="my-4" />
          {!order?.items?.length ? (
            <p className="text-slate-400 text-sm">No items yet. Add from menu.</p>
          ) : (
            <div className="space-y-3">
              {order.items.map((item) => (
                <div key={item.id} className="flex justify-between items-center gap-2">
                  <div className="flex-1">
                    <p className="text-sm font-medium">
                      {item.is_veg ? '🟢' : '🔴'} {item.item_name} x{item.quantity}
                    </p>
                    <p className="text-sm text-slate-600">{formatRupee(item.line_total)}</p>
                  </div>
                  {order.can_edit && (
                    <div className="flex items-center gap-1">
                      <button type="button" onClick={() => updateQty(item.id, item.quantity - 1)} className="px-2 border rounded">−</button>
                      <span className="w-6 text-center text-sm">{item.quantity}</span>
                      <button type="button" onClick={() => updateQty(item.id, item.quantity + 1)} className="px-2 border rounded">+</button>
                      <button type="button" onClick={() => removeItem(item.id)} className="ml-1 text-red-500">🗑️</button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
          <hr className="my-4" />
          <div className="text-sm space-y-1">
            <p>Items: {itemCount}</p>
            <p className="font-bold text-lg">Subtotal: {formatRupee(subtotal)}</p>
            {order?.estimated_prep_minutes > 0 && (
              <p className="text-amber-600">⏱️ Est. {order.estimated_prep_minutes}-{order.estimated_prep_minutes + 5} min</p>
            )}
          </div>
          <div className="mt-4 flex flex-col gap-2">
            {order?.can_edit && (
              <>
                <button type="button" onClick={handleCancel} className="py-2 border border-red-200 rounded-lg text-sm text-red-600">
                  ❌ Cancel Order
                </button>
                <button type="button" onClick={clearAll} className="py-2 border rounded-lg text-sm text-red-600">
                  🗑️ Clear All
                </button>
                <button
                  type="button"
                  onClick={sendToKitchen}
                  disabled={sending || !order?.items?.length}
                  className="py-3 rounded-lg bg-green-600 text-white font-semibold hover:bg-green-700 disabled:opacity-50"
                >
                  ✅ SEND TO KITCHEN
                </button>
              </>
            )}
            {order && !order.can_edit && (
              <button type="button" onClick={() => navigate('/waiter/orders')} className="py-2 bg-blue-600 text-white rounded-lg">
                View Order Status →
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
