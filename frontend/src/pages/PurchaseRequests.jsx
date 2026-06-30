import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { productsAPI, suppliersAPI } from '../api/index';
import storeAPI from '../api/store';
import Modal from '../components/Modal';

const STATUS_LABELS = {
  draft: 'Draft',
  pending_fb: '⏳ Pending F&B Manager',
  pending_purchase: '📋 Pending Purchase Manager',
  converted: '✅ Converted to PO',
  rejected: '❌ Rejected',
};

export default function PurchaseRequests() {
  const { isAdmin, isManager, isChef, role } = useAuth();
  const canCreate = ['chef', 'kitchen_staff', 'staff', 'admin', 'manager'].includes(role);
  const isFBManager = isAdmin || isManager;
  const [requests, setRequests] = useState([]);
  const [products, setProducts] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [modal, setModal] = useState(false);
  const [approveModal, setApproveModal] = useState(null);
  const [convertModal, setConvertModal] = useState(null);
  const [form, setForm] = useState({ notes: '', lines: [{ product: '', quantity_requested: '' }] });
  const [approvedLines, setApprovedLines] = useState({});
  const [supplierId, setSupplierId] = useState('');

  const load = async () => {
    const [{ data: reqs }, { data: prods }, { data: sups }] = await Promise.all([
      stockAPI.purchaseRequests(),
      productsAPI.list(),
      suppliersAPI.list(),
    ]);
    setRequests(Array.isArray(reqs) ? reqs : reqs.results || []);
    setProducts(Array.isArray(prods) ? prods : prods.results || []);
    setSuppliers(Array.isArray(sups) ? sups : sups.results || []);
  };

  useEffect(() => { load(); }, []);

  const create = async () => {
    await stockAPI.createPurchaseRequest({
      notes: form.notes,
      status: 'draft',
      lines: form.lines.filter((l) => l.product).map((l) => ({
        product: Number(l.product),
        quantity_requested: Number(l.quantity_requested),
      })),
    });
    setModal(false);
    load();
  };

  const openApprove = (req) => {
    const init = {};
    req.lines.forEach((l) => { init[l.id] = l.quantity_requested; });
    setApprovedLines(init);
    setApproveModal(req);
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold">Purchase Requests</h1>
          <p className="text-slate-500 text-sm">Chef/Store → F&B Manager → Purchase Manager → PO</p>
        </div>
        {canCreate && (
          <button type="button" onClick={() => setModal(true)} className="bg-blue-600 text-white px-5 py-2.5 rounded-lg font-medium">+ New Request</button>
        )}
      </div>

      <div className="bg-slate-100 rounded-xl p-4 text-sm">
        <p className="font-semibold mb-2">Workflow Handoffs</p>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="bg-white px-3 py-1 rounded-full">1. Chef/Store creates → Submit</span>
          <span>→</span>
          <span className="bg-white px-3 py-1 rounded-full">2. F&B Manager approves/adjusts</span>
          <span>→</span>
          <span className="bg-white px-3 py-1 rounded-full">3. Purchase Manager converts to PO</span>
        </div>
      </div>

      <div className="space-y-4">
        {requests.map((req) => (
          <div key={req.id} className="bg-white border rounded-xl p-5">
            <div className="flex justify-between items-start">
              <div>
                <p className="font-bold">{req.request_no}</p>
                <p className="text-sm text-slate-500">By {req.requested_by_name} — {STATUS_LABELS[req.status]}</p>
              </div>
              <div className="flex gap-2">
                {req.status === 'draft' && canCreate && (
                  <button type="button" onClick={() => stockAPI.createPurchaseRequest({ id: req.id, status: 'pending_fb' }).then(load)} className="text-sm bg-blue-100 text-blue-700 px-3 py-1 rounded-lg">Submit</button>
                )}
                {req.status === 'pending_fb' && isFBManager && (
                  <>
                    <button type="button" onClick={() => openApprove(req)} className="text-sm bg-green-100 text-green-700 px-3 py-1 rounded-lg">Approve</button>
                    <button type="button" onClick={() => stockAPI.createPurchaseRequest({ id: req.id, status: 'rejected' }).then(load)} className="text-sm bg-red-100 text-red-700 px-3 py-1 rounded-lg">Reject</button>
                  </>
                )}
                {req.status === 'pending_purchase' && isFBManager && (
                  <button type="button" onClick={() => setConvertModal(req)} className="text-sm bg-purple-100 text-purple-700 px-3 py-1 rounded-lg">Convert to PO</button>
                )}
              </div>
            </div>
            <ul className="mt-3 text-sm space-y-1">
              {req.lines?.map((l) => (
                <li key={l.id}>{l.product_name} — req: {l.quantity_requested}{l.quantity_approved != null ? `, approved: ${l.quantity_approved}` : ''}</li>
              ))}
            </ul>
            {req.fb_notes && <p className="text-xs text-slate-500 mt-2">F&B notes: {req.fb_notes}</p>}
          </div>
        ))}
      </div>

      <Modal open={modal} title="New Purchase Request" onClose={() => setModal(false)}>
        <div className="space-y-3">
          {form.lines.map((line, idx) => (
            <div key={idx} className="flex gap-2">
              <select value={line.product} onChange={(e) => { const n = [...form.lines]; n[idx].product = e.target.value; setForm({ ...form, lines: n }); }} className="flex-1 border rounded-lg px-3 py-2">
                <option value="">Product...</option>
                {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <input type="number" placeholder="Qty" value={line.quantity_requested} onChange={(e) => { const n = [...form.lines]; n[idx].quantity_requested = e.target.value; setForm({ ...form, lines: n }); }} className="w-24 border rounded-lg px-3 py-2" />
            </div>
          ))}
          <button type="button" onClick={() => setForm({ ...form, lines: [...form.lines, { product: '', quantity_requested: '' }] })} className="text-blue-600 text-sm">+ Add line</button>
          <textarea placeholder="Notes..." value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="w-full border rounded-lg px-3 py-2" />
          <button type="button" onClick={create} className="bg-blue-600 text-white px-6 py-2 rounded-lg">Create Draft</button>
        </div>
      </Modal>

      <Modal open={!!approveModal} title="F&B Manager Approval" onClose={() => setApproveModal(null)}>
        {approveModal?.lines?.map((l) => (
          <div key={l.id} className="flex justify-between items-center mb-2">
            <span className="text-sm">{l.product_name}</span>
            <input type="number" value={approvedLines[l.id]} onChange={(e) => setApprovedLines({ ...approvedLines, [l.id]: e.target.value })} className="w-24 border rounded px-2 py-1" />
          </div>
        ))}
        <button type="button" onClick={() => storeAPI.approvePurchaseRequest(approveModal.id, { lines: approvedLines }).then(() => { setApproveModal(null); load(); })} className="mt-4 bg-green-600 text-white px-6 py-2 rounded-lg w-full">
          Approve & Send to Purchase
        </button>
      </Modal>

      <Modal open={!!convertModal} title="Convert to Vendor PO" onClose={() => setConvertModal(null)}>
        <select value={supplierId} onChange={(e) => setSupplierId(e.target.value)} className="w-full border rounded-lg px-3 py-2 mb-4">
          <option value="">Select supplier...</option>
          {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <button type="button" onClick={() => storeAPI.convertToPO(convertModal.id, Number(supplierId)).then(() => { setConvertModal(null); load(); })} className="bg-purple-600 text-white px-6 py-2 rounded-lg w-full">
          Create Purchase Orders
        </button>
      </Modal>
    </div>
  );
}
