import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';
import { inventoryAPI, orderAPI } from '../services/api';
import { Package, ShoppingCart, AlertTriangle, TrendingUp } from 'lucide-react';

export default function DashboardPage() {
  const [stats,    setStats]    = useState({ products: 0, orders: 0, lowStock: 0, revenue: 0 });
  const [orders,   setOrders]   = useState([]);
  const [loading,  setLoading]  = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [prodRes, ordRes] = await Promise.all([
        inventoryAPI.getProducts(),
        orderAPI.getAllOrders(),
      ]);
      const products = prodRes.data || [];
      const allOrders = ordRes.data || [];
      const lowStock  = products.filter(p => p.quantity < 10).length;
      const revenue   = allOrders.reduce((s, o) => s + (o.total_amount || 0), 0);
      setStats({ products: products.length, orders: allOrders.length, lowStock, revenue });
      setOrders(allOrders.slice(0, 10));
    } catch {
      // demo data if API not connected
      setStats({ products: 48, orders: 127, lowStock: 5, revenue: 284500 });
      setOrders(demoOrders);
    } finally {
      setLoading(false);
    }
  };

  const chartData = [
    { month: 'Jan', orders: 32, revenue: 48000 },
    { month: 'Feb', orders: 45, revenue: 67000 },
    { month: 'Mar', orders: 38, revenue: 54000 },
    { month: 'Apr', orders: 52, revenue: 78000 },
    { month: 'May', orders: 61, revenue: 91000 },
    { month: 'Jun', orders: 48, revenue: 72000 },
  ];

  const cards = [
    { label: 'Total Products',  value: stats.products, icon: Package,       color: '#3b82f6', bg: '#eff6ff' },
    { label: 'Total Orders',    value: stats.orders,   icon: ShoppingCart,  color: '#10b981', bg: '#f0fdf4' },
    { label: 'Low Stock Items', value: stats.lowStock, icon: AlertTriangle, color: '#f59e0b', bg: '#fffbeb' },
    { label: 'Revenue (₹)',     value: `₹${stats.revenue.toLocaleString()}`, icon: TrendingUp, color: '#8b5cf6', bg: '#faf5ff' },
  ];

  if (loading) return <div style={s.loading}>Loading dashboard...</div>;

  return (
    <div>
      <h2 style={s.heading}>Dashboard</h2>

      {/* Stats Cards */}
      <div style={s.grid4}>
        {cards.map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} style={s.statCard}>
            <div style={{ ...s.statIcon, background: bg }}>
              <Icon size={22} color={color} />
            </div>
            <div>
              <div style={s.statVal}>{value}</div>
              <div style={s.statLabel}>{label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div style={s.grid2}>
        <div style={s.card}>
          <h3 style={s.cardTitle}>Monthly Orders</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chartData}>
              <XAxis dataKey="month" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="orders" fill="#3b82f6" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div style={s.card}>
          <h3 style={s.cardTitle}>Revenue Trend (₹)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={chartData}>
              <XAxis dataKey="month" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Line type="monotone" dataKey="revenue" stroke="#10b981" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Orders */}
      <div style={s.card}>
        <h3 style={s.cardTitle}>Recent Orders</h3>
        <table style={s.table}>
          <thead>
            <tr>{['Order ID','User','Status','Amount','Date'].map(h => (
              <th key={h} style={s.th}>{h}</th>
            ))}</tr>
          </thead>
          <tbody>
            {orders.map(o => (
              <tr key={o.id} style={s.tr}>
                <td style={s.td}>#{o.id}</td>
                <td style={s.td}>User #{o.user_id}</td>
                <td style={s.td}><StatusBadge status={o.status} /></td>
                <td style={s.td}>₹{Number(o.total_amount).toLocaleString()}</td>
                <td style={s.td}>{new Date(o.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function StatusBadge({ status }) {
  const colors = {
    pending:    { bg: '#fef9c3', color: '#854d0e' },
    confirmed:  { bg: '#dbeafe', color: '#1e40af' },
    processing: { bg: '#fae8ff', color: '#6b21a8' },
    shipped:    { bg: '#d1fae5', color: '#065f46' },
    delivered:  { bg: '#dcfce7', color: '#14532d' },
    cancelled:  { bg: '#fee2e2', color: '#991b1b' },
  };
  const c = colors[status] || { bg: '#f1f5f9', color: '#475569' };
  return <span style={{ ...c, padding: '2px 10px', borderRadius: 20, fontSize: 12, fontWeight: 600 }}>{status}</span>;
}

const demoOrders = [
  { id: 101, user_id: 1, status: 'delivered', total_amount: 12500, created_at: new Date() },
  { id: 102, user_id: 2, status: 'shipped',   total_amount: 8900,  created_at: new Date() },
  { id: 103, user_id: 3, status: 'pending',   total_amount: 23400, created_at: new Date() },
  { id: 104, user_id: 1, status: 'confirmed', total_amount: 5600,  created_at: new Date() },
  { id: 105, user_id: 4, status: 'cancelled', total_amount: 3200,  created_at: new Date() },
];

const s = {
  loading:   { textAlign: 'center', padding: 60, color: '#64748b', fontSize: 16 },
  heading:   { fontSize: 22, fontWeight: 700, color: '#0f172a', marginBottom: 20 },
  grid4:     { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16, marginBottom: 20 },
  grid2:     { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 },
  statCard:  { background: '#fff', borderRadius: 12, padding: '20px', display: 'flex', alignItems: 'center', gap: 16, boxShadow: '0 1px 3px rgba(0,0,0,0.08)' },
  statIcon:  { width: 48, height: 48, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 },
  statVal:   { fontSize: 24, fontWeight: 700, color: '#0f172a' },
  statLabel: { fontSize: 12, color: '#64748b', marginTop: 2 },
  card:      { background: '#fff', borderRadius: 12, padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.08)', marginBottom: 16 },
  cardTitle: { fontSize: 15, fontWeight: 600, color: '#1e293b', marginBottom: 16 },
  table:     { width: '100%', borderCollapse: 'collapse' },
  th:        { textAlign: 'left', padding: '8px 12px', fontSize: 12, fontWeight: 600, color: '#64748b', borderBottom: '1px solid #e2e8f0', background: '#f8fafc' },
  td:        { padding: '10px 12px', fontSize: 13, color: '#374151', borderBottom: '1px solid #f1f5f9' },
  tr:        { transition: 'background 0.1s' },
};
