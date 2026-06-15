import React, { useState, useEffect } from 'react';
import { inventoryAPI } from '../services/api';
import toast from 'react-hot-toast';
import { Plus, Search, Edit2, ArrowUpDown, Package, X } from 'lucide-react';

export default function ProductsPage() {
  const [products,  setProducts]  = useState([]);
  const [search,    setSearch]    = useState('');
  const [loading,   setLoading]   = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [showStock, setShowStock] = useState(null); // product for stock adjust
  const [editProd,  setEditProd]  = useState(null);

  useEffect(() => { loadProducts(); }, []);

  const loadProducts = async () => {
    try {
      const res = await inventoryAPI.getProducts();
      setProducts(res.data);
    } catch {
      setProducts(demoProducts);
    } finally { setLoading(false); }
  };

  const filtered = products.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.sku.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <div style={s.topRow}>
        <h2 style={s.heading}>Products & Stock</h2>
        <button style={s.addBtn} onClick={() => { setEditProd(null); setShowModal(true); }}>
          <Plus size={16} /> Add Product
        </button>
      </div>

      {/* Search */}
      <div style={s.searchWrap}>
        <Search size={16} color="#94a3b8" style={s.searchIcon} />
        <input
          style={s.searchInput} placeholder="Search by name or SKU..."
          value={search} onChange={e => setSearch(e.target.value)}
        />
      </div>

      {/* Table */}
      <div style={s.card}>
        {loading ? <div style={s.loading}>Loading products...</div> : (
          <table style={s.table}>
            <thead>
              <tr>
                {['Name', 'SKU', 'Category', 'Quantity', 'Price (₹)', 'Warehouse', 'Actions'].map(h => (
                  <th key={h} style={s.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map(p => (
                <tr key={p.id} style={s.tr}>
                  <td style={s.td}><strong>{p.name}</strong></td>
                  <td style={s.td}><code style={s.code}>{p.sku}</code></td>
                  <td style={s.td}>{p.category || '—'}</td>
                  <td style={s.td}>
                    <span style={{ color: p.quantity < 10 ? '#ef4444' : '#10b981', fontWeight: 600 }}>
                      {p.quantity} {p.quantity < 10 && '⚠️'}
                    </span>
                  </td>
                  <td style={s.td}>₹{Number(p.price).toLocaleString()}</td>
                  <td style={s.td}>{p.warehouse_id}</td>
                  <td style={s.td}>
                    <div style={s.actions}>
                      <button style={s.iconBtn} title="Edit" onClick={() => { setEditProd(p); setShowModal(true); }}>
                        <Edit2 size={14} />
                      </button>
                      <button style={{ ...s.iconBtn, color: '#3b82f6' }} title="Adjust Stock"
                        onClick={() => setShowStock(p)}>
                        <ArrowUpDown size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showModal && <ProductModal product={editProd} onClose={() => setShowModal(false)} onSave={loadProducts} />}
      {showStock && <StockModal product={showStock} onClose={() => setShowStock(null)} onSave={loadProducts} />}
    </div>
  );
}

// ── Add / Edit Product Modal ───────────────────────────────
function ProductModal({ product, onClose, onSave }) {
  const [form, setForm] = useState(product || { name: '', sku: '', quantity: 0, price: '', warehouse_id: 'WH-HYD-01', category: '' });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (product) {
        await inventoryAPI.updateProduct(product.id, { quantity: form.quantity, price: form.price });
        toast.success('Product updated!');
      } else {
        await inventoryAPI.createProduct(form);
        toast.success('Product created!');
      }
      onSave(); onClose();
    } catch { } finally { setSaving(false); }
  };

  return (
    <div style={s.overlay}>
      <div style={s.modal}>
        <div style={s.modalHead}>
          <h3 style={s.modalTitle}>{product ? 'Edit Product' : 'Add New Product'}</h3>
          <button style={s.closeBtn} onClick={onClose}><X size={18} /></button>
        </div>
        <form onSubmit={handleSubmit} style={s.modalForm}>
          {[
            { key: 'name',         label: 'Product Name',  type: 'text',   disabled: !!product },
            { key: 'sku',          label: 'SKU',           type: 'text',   disabled: !!product },
            { key: 'category',     label: 'Category',      type: 'text' },
            { key: 'warehouse_id', label: 'Warehouse ID',  type: 'text' },
            { key: 'quantity',     label: 'Quantity',      type: 'number' },
            { key: 'price',        label: 'Price (₹)',     type: 'number' },
          ].map(({ key, label, type, disabled }) => (
            <div key={key} style={s.mField}>
              <label style={s.mLabel}>{label}</label>
              <input required style={{ ...s.mInput, background: disabled ? '#f8fafc' : '#fff' }}
                type={type} disabled={disabled}
                value={form[key]}
                onChange={e => setForm({ ...form, [key]: e.target.value })}
              />
            </div>
          ))}
          <button type="submit" style={s.saveBtn} disabled={saving}>
            {saving ? 'Saving...' : 'Save Product'}
          </button>
        </form>
      </div>
    </div>
  );
}

// ── Stock Adjust Modal ─────────────────────────────────────
function StockModal({ product, onClose, onSave }) {
  const [qty,    setQty]    = useState(0);
  const [reason, setReason] = useState('');
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await inventoryAPI.adjustStock({ product_id: product.id, quantity: Number(qty), reason });
      toast.success('Stock adjusted!');
      onSave(); onClose();
    } catch { } finally { setSaving(false); }
  };

  return (
    <div style={s.overlay}>
      <div style={{ ...s.modal, maxWidth: 400 }}>
        <div style={s.modalHead}>
          <h3 style={s.modalTitle}>Adjust Stock — {product.name}</h3>
          <button style={s.closeBtn} onClick={onClose}><X size={18} /></button>
        </div>
        <div style={{ padding: '4px 24px 8px', color: '#64748b', fontSize: 13 }}>
          Current stock: <strong style={{ color: '#0f172a' }}>{product.quantity}</strong>
        </div>
        <form onSubmit={handleSubmit} style={s.modalForm}>
          <div style={s.mField}>
            <label style={s.mLabel}>Quantity Change</label>
            <input required style={s.mInput} type="number"
              placeholder="+50 (add) or -10 (remove)"
              value={qty} onChange={e => setQty(e.target.value)} />
          </div>
          <div style={s.mField}>
            <label style={s.mLabel}>Reason</label>
            <input required style={s.mInput} type="text"
              placeholder="e.g. New stock received, Damaged goods"
              value={reason} onChange={e => setReason(e.target.value)} />
          </div>
          <button type="submit" style={s.saveBtn} disabled={saving}>
            {saving ? 'Adjusting...' : 'Adjust Stock'}
          </button>
        </form>
      </div>
    </div>
  );
}

const demoProducts = [
  { id: 1, name: 'Laptop Dell XPS 15',     sku: 'DELL-XPS-001', quantity: 50,  price: 89999, warehouse_id: 'WH-HYD-01', category: 'Electronics' },
  { id: 2, name: 'Office Chair Ergonomic', sku: 'CHAIR-ERG-001', quantity: 8,   price: 12500, warehouse_id: 'WH-HYD-01', category: 'Furniture' },
  { id: 3, name: 'A4 Paper Ream 500',      sku: 'PAPER-A4-001',  quantity: 500, price: 350,   warehouse_id: 'WH-HYD-02', category: 'Stationery' },
  { id: 4, name: 'USB-C Hub 7-Port',       sku: 'USB-HUB-001',   quantity: 200, price: 2999,  warehouse_id: 'WH-HYD-01', category: 'Electronics' },
  { id: 5, name: 'Whiteboard Marker Set',  sku: 'WB-MRK-001',    quantity: 5,   price: 199,   warehouse_id: 'WH-HYD-02', category: 'Stationery' },
];

const s = {
  topRow:      { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  heading:     { fontSize: 22, fontWeight: 700, color: '#0f172a' },
  addBtn:      { display: 'flex', alignItems: 'center', gap: 6, background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 16px', fontSize: 14, fontWeight: 600, cursor: 'pointer' },
  searchWrap:  { position: 'relative', marginBottom: 16 },
  searchIcon:  { position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)' },
  searchInput: { width: '100%', padding: '10px 12px 10px 36px', border: '1.5px solid #e2e8f0', borderRadius: 8, fontSize: 14, outline: 'none' },
  card:        { background: '#fff', borderRadius: 12, padding: 0, boxShadow: '0 1px 3px rgba(0,0,0,0.08)', overflow: 'hidden' },
  loading:     { padding: 40, textAlign: 'center', color: '#64748b' },
  table:       { width: '100%', borderCollapse: 'collapse' },
  th:          { textAlign: 'left', padding: '10px 16px', fontSize: 12, fontWeight: 600, color: '#64748b', borderBottom: '1px solid #e2e8f0', background: '#f8fafc' },
  td:          { padding: '12px 16px', fontSize: 13, color: '#374151', borderBottom: '1px solid #f1f5f9' },
  tr:          {},
  code:        { background: '#f1f5f9', padding: '2px 6px', borderRadius: 4, fontFamily: 'monospace', fontSize: 12 },
  actions:     { display: 'flex', gap: 8 },
  iconBtn:     { background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: 6, padding: '5px 8px', cursor: 'pointer', color: '#64748b', display: 'flex', alignItems: 'center' },
  overlay:     { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 },
  modal:       { background: '#fff', borderRadius: 16, width: '90%', maxWidth: 520, maxHeight: '90vh', overflowY: 'auto', boxShadow: '0 20px 60px rgba(0,0,0,0.3)' },
  modalHead:   { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid #e2e8f0' },
  modalTitle:  { fontSize: 16, fontWeight: 700, color: '#0f172a' },
  closeBtn:    { background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' },
  modalForm:   { padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 14 },
  mField:      { display: 'flex', flexDirection: 'column', gap: 6 },
  mLabel:      { fontSize: 13, fontWeight: 600, color: '#374151' },
  mInput:      { padding: '9px 12px', border: '1.5px solid #e2e8f0', borderRadius: 8, fontSize: 14, outline: 'none' },
  saveBtn:     { background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '11px', fontSize: 14, fontWeight: 600, cursor: 'pointer', marginTop: 4 },
};
