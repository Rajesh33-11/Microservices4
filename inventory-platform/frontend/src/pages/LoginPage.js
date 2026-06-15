import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import { Package, Eye, EyeOff } from 'lucide-react';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate  = useNavigate();
  const [form, setForm]       = useState({ email: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [showPass, setShowPass] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(form.email, form.password);
      toast.success('Login successful!');
      navigate('/dashboard');
    } catch {
      toast.error('Invalid email or password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={s.page}>
      <div style={s.card}>
        <div style={s.icon}><Package size={32} color="#3b82f6" /></div>
        <h1 style={s.title}>Inventory Manager</h1>
        <p style={s.sub}>Sign in to your account</p>

        <form onSubmit={handleSubmit} style={s.form}>
          <div style={s.field}>
            <label style={s.label}>Email</label>
            <input
              type="email" required style={s.input}
              placeholder="admin@company.com"
              value={form.email}
              onChange={e => setForm({ ...form, email: e.target.value })}
            />
          </div>

          <div style={s.field}>
            <label style={s.label}>Password</label>
            <div style={s.passWrap}>
              <input
                type={showPass ? 'text' : 'password'} required style={{ ...s.input, paddingRight: 40 }}
                placeholder="••••••••"
                value={form.password}
                onChange={e => setForm({ ...form, password: e.target.value })}
              />
              <button type="button" style={s.eyeBtn} onClick={() => setShowPass(!showPass)}>
                {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <button type="submit" style={{ ...s.btn, opacity: loading ? 0.7 : 1 }} disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div style={s.hint}>
          <strong>Demo:</strong> admin@company.com / Admin@123
        </div>
      </div>
    </div>
  );
}

const s = {
  page:     { minHeight: '100vh', background: 'linear-gradient(135deg, #0f172a 0%, #1e3a5f 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center' },
  card:     { background: '#fff', borderRadius: 16, padding: '40px 36px', width: 380, boxShadow: '0 25px 50px rgba(0,0,0,0.3)' },
  icon:     { textAlign: 'center', marginBottom: 12 },
  title:    { textAlign: 'center', fontSize: 22, fontWeight: 700, color: '#0f172a', marginBottom: 4 },
  sub:      { textAlign: 'center', color: '#64748b', fontSize: 14, marginBottom: 28 },
  form:     { display: 'flex', flexDirection: 'column', gap: 16 },
  field:    { display: 'flex', flexDirection: 'column', gap: 6 },
  label:    { fontSize: 13, fontWeight: 600, color: '#374151' },
  input:    { padding: '10px 12px', border: '1.5px solid #e2e8f0', borderRadius: 8, fontSize: 14, outline: 'none', width: '100%' },
  passWrap: { position: 'relative' },
  eyeBtn:   { position: 'absolute', right: 10, top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' },
  btn:      { background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '12px', fontSize: 15, fontWeight: 600, cursor: 'pointer', marginTop: 4 },
  hint:     { marginTop: 20, padding: '10px 12px', background: '#f0f9ff', borderRadius: 8, fontSize: 12, color: '#0369a1', textAlign: 'center' },
};
