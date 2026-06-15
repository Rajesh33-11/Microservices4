import React, { useState, useEffect } from 'react';
import { userAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import { UserPlus, Trash2, X, ShieldCheck } from 'lucide-react';

const ROLES = ['admin', 'operations', 'warehouse', 'procurement', 'support'];
const ROLE_COLORS = {
  admin:       { bg: '#fae8ff', color: '#6b21a8' },
  operations:  { bg: '#dbeafe', color: '#1e40af' },
  warehouse:   { bg: '#d1fae5', color: '#065f46' },
  procurement: { bg: '#fef9c3', color: '#854d0e' },
  support:     { bg: '#f1f5f9', color: '#475569' },
};

export default function UsersPage() {
  const { user: currentUser } = useAuth();
  const [users,   setUsers]   = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);

  useEffect(() => { loadUsers(); }, []);

  const loadUsers = async () => {
    try {
      const res = await userAPI.getUsers();
      setUsers(res.data);
    } catch {
      setUsers(demoUsers);
    } finally { setLoading(false); }
  };

  const handleDeactivate = async (id) => {
    if (!window.confirm('Deactivate this user?')) return;
    try {
      await userAPI.deleteUser(id);
      toast.success('User deactivated');
      loadUsers();
    } catch {}
  };

  const isAdmin = currentUser?.role === 'admin';

  return (
    <div>
      <div style={s.topRow}>
        <h2 style={s.heading}>Users Management</h2>
        {isAdmin && (
          <button style={s.addBtn} onClick={() => setShowAdd(true)}>
            <UserPlus size={16} /> Add User
          </button>
        )}
      </div>

      {!isAdmin && (
        <div style={s.notice}>
          <ShieldCheck size={16} /> You need Admin role to manage users.
        </div>
      )}

      <div style={s.card}>
        {loading ? <div style={s.loading}>Loading users...</div> : (
          <table style={s.table}>
            <thead>
              <tr>{['Name', 'Email', 'Role', 'Team', 'Status', 'Last Login', ...(isAdmin ? ['Actions'] : [])].map(h => (
                <th key={h} style={s.th}>{h}</th>
              ))}</tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id}>
                  <td style={s.td}>
                    <div style={s.nameCell}>
                      <div style={s.avatar}>{u.name[0].toUpperCase()}</div>
                      <span style={s.name}>{u.name}</span>
                    </div>
                  </td>
                  <td style={s.td}>{u.email}</td>
                  <td style={s.td}>
                    <span style={{ ...ROLE_COLORS[u.role], ...s.badge }}>{u.role}</span>
                  </td>
                  <td style={s.td}>{u.team || '—'}</td>
                  <td style={s.td}>
                    <span style={{ color: u.is_active ? '#10b981' : '#ef4444', fontWeight: 600, fontSize: 12 }}>
                      {u.is_active ? '● Active' : '● Inactive'}
                    </span>
                  </td>
                  <td style={s.td}>{u.last_login ? new Date(u.last_login).toLocaleDateString() : 'Never'}</td>
                  {isAdmin && (
                    <td style={s.td}>
                      {u.id !== currentUser?.id && (
                        <button style={s.deleteBtn} onClick={() => handleDeactivate(u.id)}>
                          <Trash2 size={14} />
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showAdd && <AddUserModal onClose={() => setShowAdd(false)} onSave={loadUsers} />}
    </div>
  );
}

function AddUserModal({ onClose, onSave }) {
  const [form, setForm]   = useState({ name: '', email: '', password: '', role: 'support', team: '' });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await userAPI.createUser(form);
      toast.success('User created successfully!');
      onSave(); onClose();
    } catch {} finally { setSaving(false); }
  };

  return (
    <div style={s.overlay}>
      <div style={s.modal}>
        <div style={s.modalHead}>
          <h3 style={s.modalTitle}>Add New User</h3>
          <button style={s.closeBtn} onClick={onClose}><X size={18} /></button>
        </div>
        <form onSubmit={handleSubmit} style={s.modalForm}>
          {[
            { key: 'name',     label: 'Full Name',  type: 'text',     placeholder: 'Ravi Kumar' },
            { key: 'email',    label: 'Email',       type: 'email',    placeholder: 'ravi@company.com' },
            { key: 'password', label: 'Password',    type: 'password', placeholder: 'Min 8 characters' },
            { key: 'team',     label: 'Team',        type: 'text',     placeholder: 'e.g. Operations, Warehouse' },
          ].map(({ key, label, type, placeholder }) => (
            <div key={key} style={s.mField}>
              <label style={s.mLabel}>{label}</label>
              <input required={key !== 'team'} style={s.mInput} type={type} placeholder={placeholder}
                value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} />
            </div>
          ))}
          <div style={s.mField}>
            <label style={s.mLabel}>Role</label>
            <select style={s.mInput} value={form.role}
              onChange={e => setForm({ ...form, role: e.target.value })}>
              {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          <button type="submit" style={s.saveBtn} disabled={saving}>
            {saving ? 'Creating...' : 'Create User'}
          </button>
        </form>
      </div>
    </div>
  );
}

const demoUsers = [
  { id: 1, name: 'Admin User',       email: 'admin@company.com',    role: 'admin',       team: 'IT',         is_active: true,  last_login: new Date() },
  { id: 2, name: 'Ravi Kumar',       email: 'ravi@company.com',     role: 'operations',  team: 'Operations', is_active: true,  last_login: new Date() },
  { id: 3, name: 'Priya Sharma',     email: 'priya@company.com',    role: 'warehouse',   team: 'Warehouse',  is_active: true,  last_login: null },
  { id: 4, name: 'Sanjay Reddy',     email: 'sanjay@company.com',   role: 'procurement', team: 'Purchase',   is_active: true,  last_login: new Date() },
  { id: 5, name: 'Ananya Patel',     email: 'ananya@company.com',   role: 'support',     team: 'Support',    is_active: false, last_login: null },
];

const s = {
  topRow:     { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  heading:    { fontSize: 22, fontWeight: 700, color: '#0f172a' },
  addBtn:     { display: 'flex', alignItems: 'center', gap: 6, background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 16px', fontSize: 14, fontWeight: 600, cursor: 'pointer' },
  notice:     { display: 'flex', alignItems: 'center', gap: 8, background: '#fef9c3', border: '1px solid #fde68a', borderRadius: 8, padding: '10px 14px', fontSize: 13, color: '#854d0e', marginBottom: 16 },
  card:       { background: '#fff', borderRadius: 12, overflow: 'hidden', boxShadow: '0 1px 3px rgba(0,0,0,0.08)' },
  loading:    { padding: 40, textAlign: 'center', color: '#64748b' },
  table:      { width: '100%', borderCollapse: 'collapse' },
  th:         { textAlign: 'left', padding: '10px 16px', fontSize: 12, fontWeight: 600, color: '#64748b', borderBottom: '1px solid #e2e8f0', background: '#f8fafc' },
  td:         { padding: '12px 16px', fontSize: 13, color: '#374151', borderBottom: '1px solid #f1f5f9' },
  nameCell:   { display: 'flex', alignItems: 'center', gap: 10 },
  avatar:     { width: 30, height: 30, borderRadius: '50%', background: '#3b82f6', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 12, flexShrink: 0 },
  name:       { fontWeight: 600, color: '#0f172a' },
  badge:      { padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 600, textTransform: 'capitalize' },
  deleteBtn:  { background: '#fee2e2', border: 'none', borderRadius: 6, padding: '5px 8px', cursor: 'pointer', color: '#ef4444', display: 'flex', alignItems: 'center' },
  overlay:    { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 },
  modal:      { background: '#fff', borderRadius: 16, width: '90%', maxWidth: 460, maxHeight: '90vh', overflowY: 'auto', boxShadow: '0 20px 60px rgba(0,0,0,0.3)' },
  modalHead:  { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid #e2e8f0' },
  modalTitle: { fontSize: 16, fontWeight: 700, color: '#0f172a' },
  closeBtn:   { background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' },
  modalForm:  { padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 14 },
  mField:     { display: 'flex', flexDirection: 'column', gap: 6 },
  mLabel:     { fontSize: 13, fontWeight: 600, color: '#374151' },
  mInput:     { padding: '9px 12px', border: '1.5px solid #e2e8f0', borderRadius: 8, fontSize: 14, outline: 'none' },
  saveBtn:    { background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '11px', fontSize: 14, fontWeight: 600, cursor: 'pointer', marginTop: 4 },
};
