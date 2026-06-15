import React, { useState, useEffect } from 'react';
import { orderAPI, inventoryAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import { Plus, Eye, RefreshCw, X } from 'lucide-react';

const STATUS_OPTIONS = ['pending','confirmed','processing','shipped','delivered','cancelled'];
const STATUS_COLORS  = {
  pending:    { bg: '#fef9c3', color: '#854d0e' },
  confirmed:  { bg: '#dbeafe', color: '#1e40af' },
  processing: { bg: '#fae8ff', color: '#6b21a8' },
  shipped:    { bg: '#d1fae5', color: '#065f46' },
  delivered:  { bg: '#dcfce7', color: '#14532d' },
  cancelled:  { bg: '#fee2e2', color: '#991b1b' },
};

export default function OrdersPage() {
  const { user }  = useAuth();
  const [orders,  setOrders]  = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [viewOrder,  setViewOrder]  = useState(null);
  const [filterStatus, setFilterStatus] = useState('');

  useEffect(() => { loadOrders(); }, []);

  const loadOrders = async () => {
    try {
      const res = await orderAPI.getAllOrders({ status: filterStatus || undefined });
      setOrders(res.data);
    } catch {
      setOrders(demoOrders);
    } finally { setLoading(false); }
  };

  const handleStatusChange = async (orderId, newStatus) => {
    try {
      await orderAPI.updateStatus(orderId, newStatus);
      toast.success(`Order status updated to ${newStatus}`);
      loadOrders();
    } catch {}
  };

  const filtered = filterStatus
    ? orders.filter(o => o.status === filterStatus)
    : orders;

  return (
    <div>
      <div style={s.topRow}>
        <h2 style={s.heading}>Orders</h2>
        <button style={s.addBtn} onClick={() => setShowCreate(true)}>
          <Plus size={16} /> New Order
        </button>
      </div>

      {/* Filter tabs */}
      <div style={s.tabs}>
        {['', ...STATUS_OPTIONS].map(st => (
          <button key={st} style={{
            ...s.tab,
            background: filterStatus === st ? '#3b82f6' : 'transparent',
            color: filterStatus === st ? '#fff' : '#64748b',
          }} onClick={() => setFilterStatus(st)}>
            {st || 'All'}
          </button>
        ))}
      </div>

      <div style={s.card}>
        {loading ? <div style={s.loading}>Loading orders...</div> : (
          <table style={s.table}>
            <thead>
              <tr>{['Order #','User','Items','Amount (₹)','Status','Address','Actions'].map(h => (
                <th key={h} style={s.th}>{h}</th>
              ))}</tr>
            </thead>
            <tbody>
              {filtered.map(o => (
                <tr key={o.id}>
                  <td style={s.td}><strong>#{o.id}</strong></td>
                  <td style={s.td}>User #{o.user_id}</td>
                  <td style={s.td}>{o.items?.length ?? '—'} items</td>
                  <td style={s.td}><strong>₹{Number(o.total_amount).toLocaleString()}</strong></td>
                  <td style={s.td}>
                    <select
                      style={{ ...STATUS_COLORS[o.status], ...s.statusSelect }}
                      value={o.status}
                      onChange={e => handleStatusChange(o.id, e.target.value)}
                    >
                      {STATUS_OPTIONS.map(st => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </td>
                  <td style={{ ...s.td, maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {o.shipping_address}
                  </td>
                  <td style={s.td}>
                    <button style={s.iconBtn} onClick={() => setViewOrder(o)}>
                      <Eye size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showCreate && <CreateOrderModal onClose={() => setShowCreate(false)} onSave={loadOrders} userId={user?.id} />}
      {viewOrder  && <ViewOrderModal order={viewOrder} onClose={() => setViewOrder(null)} />}
    </div>
  );
}

// ── Create Order Modal ─────────────────────────────────────
function CreateOrderModal({ onClose, onSave, userId }) {
  const [products, setProducts] = useState([]);
  const [items,    setItems]    = useState([{ product_id: '', quantity: 1, unit_price: 0 }]);
  const [address,  setAddress]  = useState('');
  const [notes,    setNotes]    = useState('');
  const [saving,   setSaving]   = useState(false);

  useEffect(() => {
    inventoryAPI.getProducts().then(r => setProducts(r.data)).catch(() => setProducts(demoProductsSimple));
  }, []);

  const addItem    = () => setItems([...items, { product_id: '', quantity: 1, unit_price: 0 }]);
  const removeItem = (i) => setItems(items.filter((_, idx) => idx !== i));
  const updateItem = (i, field, val) => {
    const updated = [...items];
    updated[i] = { ...updated[i], [field]: val };
    if (field === 'product_id') {
      const prod = products.find(p => p.id === Number(val));
      if (prod) updated[i].unit_price = prod.price;
    }
    setItems(updated);
  };

  const total = items.reduce((s, i) => s + (i.quantity * i.unit_price), 0);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!address) { toast.error('Shipping address required'); return; }
    setSaving(true);
    try {
      await orderAPI.createOrder({ user_id: userId || 1, items, shipping_address: address, notes });
      toast.success('Order created!');
      onSave(); onClose();
    } catch {} finally { setSaving(false); }
  };

  return (
    <div style={s.overlay}>
      <div style={{ ...s.modal, maxWidth: 600 }}>
        <div style={s.modalHead}>
          <h3 style={s.modalTitle}>Create New Order</h3>
          <button style={s.closeBtn} onClick={onClose}><X size={18} /></button>
        </div>
        <form onSubmit={handleSubmit} style={s.modalForm}>
          <label style={s.mLabel}>Order Items</label>
          {items.map((item, i) => (
            <div key={i} style={s.itemRow}>
              <select style={{ ...s.mInput, flex: 2 }}
                value={item.product_id} onChange={e => updateItem(i, 'product_id', e.target.value)}>
                <option value="">Select product</option>
                {products.map(p => <option key={p.id} value={p.id}>{p.name} (₹{p.price})</option>)}
              </select>
              <input style={{ ...s.mInput, flex: 1 }} type="number" min="1"
                placeholder="Qty" value={item.quantity} onChange={e => updateItem(i, 'quantity', Number(e.target.value))} />
              <span style={s.itemPrice}>₹{(item.quantity * item.unit_price).toLocaleString()}</span>
              {items.length > 1 && (
                <button type="button" style={s.removeBtn} onClick={() => removeItem(i)}><X size={14} /></button>
              )}
            </div>
          ))}
          <button type="button" style={s.addItemBtn} onClick={addItem}>+ Add Item</button>
          <div style={s.totalRow}>Total: <strong>₹{total.toLocaleString()}</strong></div>

          <div style={s.mField}>
            <label style={s.mLabel}>Shipping Address</label>
            <input required style={s.mInput} type="text"
              placeholder="Building, Street, City" value={address}
              onChange={e => setAddress(e.target.value)} />
          </div>
          <div style={s.mField}>
            <label style={s.mLabel}>Notes (optional)</label>
            <input style={s.mInput} type="text" placeholder="Any special instructions"
              value={notes} onChange={e => setNotes(e.target.value)} />
          </div>
          <button type="submit" style={s.saveBtn} disabled={saving}>
            {saving ? 'Creating...' : `Place Order — ₹${total.toLocaleString()}`}
          </button>
        </form>
      </div>
    </div>
  );
}

// ── View Order Modal ───────────────────────────────────────
function ViewOrderModal({ order, onClose }) {
  return (
    <div style={s.overlay}>
      <div style={{ ...s.modal, maxWidth: 460 }}>
        <div style={s.modalHead}>
          <h3 style={s.modalTitle}>Order #{order.id} Details</h3>
          <button style={s.closeBtn} onClick={onClose}><X size={18} /></button>
        </div>
        <div style={{ padding: '20px 24px' }}>
          {[
            ['Order ID',   `#${order.id}`],
            ['Status',     order.status],
            ['Amount',     `₹${Number(order.total_amount).toLocaleString()}`],
            ['Address',    order.shipping_address],
            ['Notes',      order.notes || '—'],
            ['Created',    new Date(order.created_at).toLocaleString()],
          ].map(([k, v]) => (
            <div key={k} style={s.detailRow}>
              <span style={s.detailKey}>{k}</span>
              <span style={s.detailVal}>{v}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

const demoOrders = [
  { id: 101, user_id: 1, status: 'delivered', total_amount: 12500, shipping_address: 'Banjara Hills, Hyderabad', created_at: new Date(), items: [{}, {}] },
  { id: 102, user_id: 2, status: 'shipped',   total_amount: 8900,  shipping_address: 'Gachibowli, Hyderabad',   created_at: new Date(), items: [{}] },
  { id: 103, user_id: 3, status: 'pending',   total_amount: 23400, shipping_address: 'Madhapur, Hyderabad',     created_at: new Date(), items: [{}, {}, {}] },
];
const demoProductsSimple = [
  { id: 1, name: 'Laptop Dell XPS 15', price: 89999 },
  { id: 2, name: 'USB-C Hub',          price: 2999  },
];

const s = {
  topRow:      { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 },
  heading:     { fontSize: 22, fontWeight: 700, color: '#0f172a' },
  addBtn:      { display: 'flex', alignItems: 'center', gap: 6, background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 16px', fontSize: 14, fontWeight: 600, cursor: 'pointer' },
  tabs:        { display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 16 },
  tab:         { padding: '6px 14px', border: '1.5px solid #e2e8f0', borderRadius: 20, fontSize: 12, fontWeight: 600, cursor: 'pointer', textTransform: 'capitalize' },
  card:        { background: '#fff', borderRadius: 12, overflow: 'hidden', boxShadow: '0 1px 3px rgba(0,0,0,0.08)' },
  loading:     { padding: 40, textAlign: 'center', color: '#64748b' },
  table:       { width: '100%', borderCollapse: 'collapse' },
  th:          { textAlign: 'left', padding: '10px 16px', fontSize: 12, fontWeight: 600, color: '#64748b', borderBottom: '1px solid #e2e8f0', background: '#f8fafc' },
  td:          { padding: '12px 16px', fontSize: 13, color: '#374151', borderBottom: '1px solid #f1f5f9' },
  statusSelect:{ border: 'none', borderRadius: 20, padding: '3px 10px', fontSize: 12, fontWeight: 600, cursor: 'pointer' },
  iconBtn:     { background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: 6, padding: '5px 8px', cursor: 'pointer', color: '#3b82f6', display: 'flex', alignItems: 'center' },
  overlay:     { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 },
  modal:       { background: '#fff', borderRadius: 16, width: '90%', maxWidth: 520, maxHeight: '90vh', overflowY: 'auto', boxShadow: '0 20px 60px rgba(0,0,0,0.3)' },
  modalHead:   { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid #e2e8f0' },
  modalTitle:  { fontSize: 16, fontWeight: 700, color: '#0f172a' },
  closeBtn:    { background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' },
  modalForm:   { padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 12 },
  mField:      { display: 'flex', flexDirection: 'column', gap: 6 },
  mLabel:      { fontSize: 13, fontWeight: 600, color: '#374151' },
  mInput:      { padding: '9px 12px', border: '1.5px solid #e2e8f0', borderRadius: 8, fontSize: 14, outline: 'none' },
  itemRow:     { display: 'flex', gap: 8, alignItems: 'center' },
  itemPrice:   { fontSize: 13, color: '#10b981', fontWeight: 600, minWidth: 80 },
  removeBtn:   { background: '#fee2e2', border: 'none', borderRadius: 6, padding: '7px 8px', cursor: 'pointer', color: '#ef4444', display: 'flex', alignItems: 'center' },
  addItemBtn:  { background: 'none', border: '1.5px dashed #cbd5e1', borderRadius: 8, padding: '8px', color: '#64748b', cursor: 'pointer', fontSize: 13 },
  totalRow:    { textAlign: 'right', fontSize: 15, color: '#0f172a', padding: '8px 0', borderTop: '1px solid #f1f5f9' },
  saveBtn:     { background: '#10b981', color: '#fff', border: 'none', borderRadius: 8, padding: '12px', fontSize: 14, fontWeight: 600, cursor: 'pointer' },
  detailRow:   { display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid #f1f5f9' },
  detailKey:   { fontSize: 13, color: '#64748b', fontWeight: 500 },
  detailVal:   { fontSize: 13, color: '#0f172a', fontWeight: 600, textAlign: 'right', maxWidth: 240 },
};
