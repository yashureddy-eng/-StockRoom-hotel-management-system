import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import ordersAPI from '../api/orders';

function timeAgo(dateStr) {
  if (!dateStr) return '';
  const mins = Math.floor((Date.now() - new Date(dateStr)) / 60000);
  if (mins < 1) return 'just now';
  return `${mins} min ago`;
}

function StatusBanner({ order }) {
  if (order.status === 'ready') {
    return (
      <div className="bg-green-100 border border-green-400 text-green-800 px-3 py-2 rounded-lg animate-pulse font-semibold text-sm">
        ✅ READY FOR PICKUP! 🔔
      </div>
    );
  }
  if (order.status === 'preparing') {
    return (
      <div className="bg-amber-50 border border-amber-200 px-3 py-2 rounded-lg text-sm">
        🍳 PREPARING — {timeAgo(order.accepted_at)}
        {order.accepted_by_name && (
          <span className="block text-xs text-slate-500">Chef: {order.accepted_by_name} accepted</span>
        )}
      </div>
    );
  }
  if (order.status === 'pending') {
    return (
      <div className="bg-blue-50 border border-blue-200 px-3 py-2 rounded-lg text-sm">
        ⏳ Waiting for kitchen — {timeAgo(order.created_at)}
      </div>
    );
  }
  if (order.status === 'rejected') {
    return (
      <div className="bg-red-50 border border-red-200 px-3 py-2 rounded-lg text-sm text-red-700">
        ❌ Rejected: {order.rejection_reason}
      </div>
    );
  }
  return null;
}

export default function WaiterOrders() {
  const [orders, setOrders] = useState([]);
  const [notification, setNotification] = useState(null);
  const prevReadyRef = useRef(new Set());
  const navigate = useNavigate();

  const load = async () => {
    const { data } = await ordersAPI.listOrders({ active: 'true' });
    const list = Array.isArray(data) ? data : data.results || [];
    const readyOrders = list.filter((o) => o.status === 'ready');
    readyOrders.forEach((o) => {
      if (!prevReadyRef.current.has(o.id)) {
        setNotification(`🔔 Table ${o.table_number} food is ready! Go collect now`);
        try {
          const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBSuBzvLZiTYIGWi77+efTRAMUKfj8LZjHAY4kdfyzHksBSR3x/DdkEAKFF606euoVRQKRp/g8r5sIQUrgc7y2Yk2CBlou+/nn00QDFCn4/C2YxwGOJHX8sx5LAUkd8fw3ZBAC');
          audio.play();
        } catch { /* ignore */ }
      }
    });
    prevReadyRef.current = new Set(readyOrders.map((o) => o.id));
    setOrders(list);
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    if (notification) {
      const t = setTimeout(() => setNotification(null), 8000);
      return () => clearTimeout(t);
    }
  }, [notification]);

  const handleServed = async (id) => {
    await ordersAPI.markServed(id);
    load();
  };

  const handleBill = async (id) => {
    const { data } = await ordersAPI.generateBill(id);
    navigate(`/waiter/bill/${data.id}`);
  };

  const handleCancel = async (id) => {
    if (!window.confirm('Cancel this order?')) return;
    await ordersAPI.cancelOrder(id);
    load();
  };

  const readyCount = orders.filter((o) => o.status === 'ready').length;

  return (
    <div className="space-y-6 max-w-2xl">
      {notification && (
        <div className="fixed top-4 right-4 z-50 bg-green-600 text-white px-5 py-3 rounded-lg shadow-lg animate-bounce font-semibold">
          {notification}
        </div>
      )}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">My Active Orders</h1>
          <p className="text-slate-500 text-sm">Live order tracking</p>
        </div>
        {readyCount > 0 && (
          <span className="bg-red-500 text-white text-xs font-bold px-3 py-1 rounded-full">
            🔔 Notifications ({readyCount})
          </span>
        )}
      </div>

      {orders.length === 0 ? (
        <p className="text-slate-500">No active orders.</p>
      ) : (
        orders.map((order) => (
          <div key={order.id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex justify-between items-start mb-3">
              <div>
                <p className="font-bold">{order.order_no} | Table {order.table_number}</p>
                <p className="text-sm text-slate-500">{order.covers} persons</p>
              </div>
              <Link to={`/waiter/order/${order.table}?order=${order.id}`} className="text-blue-600 text-sm">
                View
              </Link>
            </div>
            <StatusBanner order={order} />
            <ul className="mt-3 space-y-1">
              {order.items?.map((item) => (
                <li key={item.id} className="text-sm">
                  {item.is_veg ? '🟢' : '🔴'} {item.item_name} x{item.quantity}
                  {item.is_ready && ' ✅'}
                </li>
              ))}
            </ul>
            <div className="mt-4 flex gap-2 flex-wrap">
              {order.can_edit && (
                <button
                  type="button"
                  onClick={() => handleCancel(order.id)}
                  className="py-2 px-3 border border-red-200 text-red-600 rounded-lg text-sm"
                >
                  ❌ Cancel Order
                </button>
              )}
              {order.status === 'ready' && (
                <button
                  type="button"
                  onClick={() => handleServed(order.id)}
                  className="flex-1 py-2 bg-green-600 text-white rounded-lg text-sm font-medium"
                >
                  🍽️ MARK AS SERVED
                </button>
              )}
              {order.status === 'served' && (
                <button
                  type="button"
                  onClick={() => handleBill(order.id)}
                  className="flex-1 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium"
                >
                  🧾 GENERATE BILL
                </button>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  );
}
