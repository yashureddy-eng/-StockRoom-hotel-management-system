import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import ordersAPI from '../api/orders';

function formatRupee(n) {
  return `₹${Number(n).toFixed(2)}`;
}

const EMOJIS = ['😞', '😐', '🙂', '😊', '🤩'];
const BEVERAGE_CATS = ['hot_drinks', 'cold_drinks', 'juices'];

function BillSection({ title, items }) {
  if (!items.length) return null;
  return (
    <>
      <p className="font-bold mt-3">{title}</p>
      {items.map((i) => (
        <div key={i.id} className="flex justify-between">
          <span>
            {i.item_name} x{i.quantity}
            {i.is_complimentary ? ' COMP' : ''}
          </span>
          <span>{formatRupee(i.line_total)}</span>
        </div>
      ))}
    </>
  );
}

function SplitBillModal({ order, bill, onClose }) {
  const [persons, setPersons] = useState(2);
  const [assignments, setAssignments] = useState({});
  const [splits, setSplits] = useState(null);

  useEffect(() => {
    const init = {};
    order.items.forEach((item) => { init[item.id] = 1; });
    setAssignments(init);
  }, [order]);

  const generate = async () => {
    const groups = {};
    for (let p = 1; p <= persons; p += 1) groups[p] = [];
    Object.entries(assignments).forEach(([itemId, person]) => {
      groups[person].push(Number(itemId));
    });
    const splitPayload = Object.entries(groups)
      .filter(([, ids]) => ids.length)
      .map(([label, item_ids]) => ({ label: `Person ${label}`, item_ids }));
    const { data } = await ordersAPI.splitBill(bill.id, splitPayload, true);
    setSplits(data.splits);
  };

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl p-6 max-w-lg w-full max-h-[90vh] overflow-y-auto font-sans">
        <h3 className="font-bold text-lg mb-4">Split Bill</h3>
        <label className="text-sm block mb-3">
          Number of people:
          <input
            type="number"
            min={2}
            max={8}
            value={persons}
            onChange={(e) => setPersons(Number(e.target.value))}
            className="ml-2 border rounded px-2 py-1 w-16"
          />
        </label>
        <div className="space-y-2 mb-4">
          {order.items.map((item) => (
            <div key={item.id} className="flex justify-between items-center text-sm border-b pb-2">
              <span>{item.item_name} x{item.quantity}</span>
              <select
                value={assignments[item.id] || 1}
                onChange={(e) => setAssignments({ ...assignments, [item.id]: Number(e.target.value) })}
                className="border rounded px-2 py-1"
              >
                {Array.from({ length: persons }, (_, i) => i + 1).map((p) => (
                  <option key={p} value={p}>Person {p}</option>
                ))}
              </select>
            </div>
          ))}
        </div>
        <button type="button" onClick={generate} className="w-full py-2 bg-blue-600 text-white rounded-lg mb-4">
          Generate Mini-Bills
        </button>
        {splits?.map((split) => (
          <div key={split.label} className="border rounded-lg p-3 mb-2 text-sm font-mono">
            <p className="font-bold">{split.label}</p>
            {split.items.map((i) => (
              <div key={i.id} className="flex justify-between">
                <span>{i.item_name}</span>
                <span>{formatRupee(i.line_total)}</span>
              </div>
            ))}
            <div className="border-t mt-2 pt-1 font-bold flex justify-between">
              <span>Total</span>
              <span>{formatRupee(split.total_amount)}</span>
            </div>
          </div>
        ))}
        <button type="button" onClick={onClose} className="w-full py-2 border rounded-lg mt-2">Close</button>
      </div>
    </div>
  );
}

export default function WaiterBill() {
  const { orderId } = useParams();
  const navigate = useNavigate();
  const { isAdmin, isManager } = useAuth();
  const canComp = isAdmin || isManager;
  const [bill, setBill] = useState(null);
  const [order, setOrder] = useState(null);
  const [payment, setPayment] = useState('upi');
  const [txnId, setTxnId] = useState('');
  const [paid, setPaid] = useState(false);
  const [emoji, setEmoji] = useState('😊');
  const [rating, setRating] = useState(5);
  const [reviewText, setReviewText] = useState('');
  const [showSplit, setShowSplit] = useState(false);

  const load = async () => {
    try {
      const { data: billData } = await ordersAPI.getBill(orderId);
      setBill(billData);
      setPaid(billData.status === 'paid');
      const { data: orderData } = await ordersAPI.getOrder(billData.order);
      setOrder(orderData);
    } catch {
      const { data: orderData } = await ordersAPI.getOrder(orderId);
      setOrder(orderData);
      if (orderData.bill) {
        setBill(orderData.bill);
        setPaid(orderData.bill.status === 'paid');
      }
    }
  };

  useEffect(() => { load(); }, [orderId]);

  const foodItems = order?.items?.filter((i) => !i.is_beverage && !BEVERAGE_CATS.includes(i.category)) || [];
  const vegItems = foodItems.filter((i) => i.is_veg);
  const nonVegItems = foodItems.filter((i) => !i.is_veg);
  const bevItems = order?.items?.filter((i) => i.is_beverage || BEVERAGE_CATS.includes(i.category)) || [];

  const handlePay = async () => {
    const { data } = await ordersAPI.payBill(bill.id, {
      payment_method: payment,
      transaction_id: txnId || `UPI${Date.now()}`,
    });
    setBill(data);
    setPaid(true);
    window.dispatchEvent(new Event('dashboard:refresh'));
  };

  const handleReview = async () => {
    await ordersAPI.submitReview({
      order_id: order.id,
      rating,
      food_rating: rating,
      service_rating: rating,
      review_text: reviewText,
      emoji_reaction: emoji,
    });
    window.dispatchEvent(new Event('dashboard:refresh'));
    navigate('/waiter/tables');
  };

  const handleComp = async (itemId) => {
    await ordersAPI.markComplimentary(bill.id, itemId, true);
    load();
  };

  const billText = () => {
    let text = `HOTEL STOCKROOM Bill ${bill?.bill_no}\nOrder ${order?.order_no}\nTable ${order?.table_number}\nTotal: ${formatRupee(bill?.total_amount)}`;
    return encodeURIComponent(text);
  };

  if (!bill || !order) return <div className="text-slate-500">Loading bill...</div>;

  const cgst = Number(bill.tax_amount) / 2;

  return (
    <div className="max-w-md mx-auto">
      <div className="bg-white border-2 border-slate-300 rounded-lg p-6 font-mono text-sm shadow-lg print:shadow-none">
        <div className="text-center space-y-1 mb-4">
          <p className="text-lg font-bold">🏨 HOTEL STOCKROOM</p>
          <p>Fine Dining Restaurant</p>
          <p className="text-xs">Ph: 9999999999 | GST: 29XXXXX</p>
        </div>
        <hr />
        <div className="my-3 space-y-1 text-xs">
          <p>Bill No  : {bill.bill_no}</p>
          <p>Order No : {order.order_no}</p>
          <p>Table    : {order.table_number}  |  Covers: {order.covers}</p>
          <p>Waiter   : {bill.waiter_name}</p>
          <p>Date     : {new Date(bill.created_at).toLocaleString()}</p>
        </div>
        <hr />
        <BillSection title="🔴 NON-VEG ITEMS" items={nonVegItems} />
        <BillSection title="🟢 VEG ITEMS" items={vegItems} />
        <BillSection title="🥤 BEVERAGES" items={bevItems} />
        {canComp && !paid && (
          <div className="font-sans mt-2 space-y-1">
            <p className="text-xs text-slate-500">Manager: mark complimentary</p>
            {order.items.map((i) => (
              <button
                key={i.id}
                type="button"
                onClick={() => handleComp(i.id)}
                className="text-xs text-blue-600 block"
              >
                COMP — {i.item_name}
              </button>
            ))}
          </div>
        )}
        <hr className="my-3" />
        <div className="space-y-1">
          <div className="flex justify-between"><span>Subtotal</span><span>{formatRupee(bill.subtotal)}</span></div>
          <div className="flex justify-between"><span>CGST @2.5%</span><span>{formatRupee(cgst)}</span></div>
          <div className="flex justify-between"><span>SGST @2.5%</span><span>{formatRupee(cgst)}</span></div>
          <div className="flex justify-between font-bold text-base border-t pt-2">
            <span>GRAND TOTAL</span><span>{formatRupee(bill.total_amount)}</span>
          </div>
        </div>
        <hr className="my-3" />
        {!paid ? (
          <div className="space-y-3 font-sans">
            <p className="font-bold">Payment</p>
            <select value={payment} onChange={(e) => setPayment(e.target.value)} className="w-full border rounded px-2 py-1">
              <option value="cash">Cash</option>
              <option value="card">Card</option>
              <option value="upi">UPI</option>
            </select>
            <input
              type="text"
              placeholder="Transaction ID (optional)"
              value={txnId}
              onChange={(e) => setTxnId(e.target.value)}
              className="w-full border rounded px-2 py-1"
            />
            <button type="button" onClick={handlePay} className="w-full py-2 bg-green-600 text-white rounded-lg font-semibold">
              ✅ Mark Paid
            </button>
            <button type="button" onClick={() => setShowSplit(true)} className="w-full py-2 border rounded-lg text-sm">
              Split Bill
            </button>
          </div>
        ) : (
          <>
            <p>Payment: {bill.payment_method?.toUpperCase()} ✅ PAID</p>
            {bill.transaction_id && <p>Txn ID: {bill.transaction_id}</p>}
            <hr className="my-3" />
            <div className="font-sans text-center space-y-2">
              <p className="font-bold">⭐ Rate your experience:</p>
              <div className="flex justify-center gap-2 text-2xl">
                {EMOJIS.map((e) => (
                  <button
                    key={e}
                    type="button"
                    onClick={() => { setEmoji(e); setRating(EMOJIS.indexOf(e) + 1); }}
                    className={emoji === e ? 'scale-125' : 'opacity-50'}
                  >
                    {e}
                  </button>
                ))}
              </div>
              <textarea
                placeholder="Optional feedback..."
                value={reviewText}
                onChange={(e) => setReviewText(e.target.value)}
                className="w-full border rounded p-2 text-sm"
                rows={2}
              />
              <button type="button" onClick={handleReview} className="w-full py-2 bg-blue-600 text-white rounded-lg">
                Submit Review
              </button>
              <p className="text-xs">Thank you! Visit us again! 🙏</p>
            </div>
          </>
        )}
      </div>
      <div className="flex flex-wrap gap-2 mt-4 justify-center font-sans">
        <button type="button" onClick={() => window.print()} className="px-4 py-2 border rounded-lg text-sm">🖨️ Print</button>
        <a
          href={`https://wa.me/?text=${billText()}`}
          target="_blank"
          rel="noreferrer"
          className="px-4 py-2 border rounded-lg text-sm"
        >
          📱 WhatsApp
        </a>
        <a
          href={`mailto:?subject=Bill ${bill.bill_no}&body=${billText()}`}
          className="px-4 py-2 border rounded-lg text-sm"
        >
          📧 Email
        </a>
        <button type="button" onClick={() => navigate('/waiter/tables')} className="px-4 py-2 border rounded-lg text-sm">Done</button>
      </div>
      {showSplit && <SplitBillModal order={order} bill={bill} onClose={() => setShowSplit(false)} />}
    </div>
  );
}
