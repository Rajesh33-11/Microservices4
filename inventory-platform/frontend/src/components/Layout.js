import React, { useState } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, Package, ShoppingCart, Users,
  LogOut, Menu, X, Bell, ChevronDown
} from 'lucide-react';

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/products',  icon: Package,         label: 'Products / Stock' },
  { to: '/orders',    icon: ShoppingCart,    label: 'Orders' },
  { to: '/users',     icon: Users,           label: 'Users' },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleLogout = () => { logout(); navigate('/login'); };

  return (
    <div style={s.wrapper}>
      {/* ── Sidebar ── */}
      <aside style={{ ...s.sidebar, width: sidebarOpen ? 240 : 64 }}>
        <div style={s.sidebarHeader}>
          {sidebarOpen && <span style={s.logo}>📦 InvManager</span>}
          <button style={s.menuBtn} onClick={() => setSidebarOpen(!sidebarOpen)}>
            {sidebarOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>

        <nav style={s.nav}>
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to} style={({ isActive }) => ({
              ...s.navItem,
              background: isActive ? '#3b82f6' : 'transparent',
              color: isActive ? '#fff' : '#94a3b8',
            })}>
              <Icon size={18} />
              {sidebarOpen && <span style={s.navLabel}>{label}</span>}
            </NavLink>
          ))}
        </nav>

        <button style={s.logoutBtn} onClick={handleLogout}>
          <LogOut size={18} />
          {sidebarOpen && <span>Logout</span>}
        </button>
      </aside>

      {/* ── Main ── */}
      <div style={s.main}>
        {/* Topbar */}
        <header style={s.topbar}>
          <h2 style={s.pageTitle}>Inventory & Order Management</h2>
          <div style={s.topbarRight}>
            <Bell size={20} color="#64748b" />
            <div style={s.userBadge}>
              <div style={s.avatar}>{user?.email?.[0]?.toUpperCase()}</div>
              <div>
                <div style={s.userName}>{user?.email}</div>
                <div style={s.userRole}>{user?.role}</div>
              </div>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main style={s.content}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}

const s = {
  wrapper:      { display: 'flex', height: '100vh', background: '#f1f5f9' },
  sidebar:      { background: '#0f172a', display: 'flex', flexDirection: 'column', transition: 'width 0.2s', flexShrink: 0 },
  sidebarHeader:{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 12px', borderBottom: '1px solid #1e293b' },
  logo:         { color: '#fff', fontWeight: 700, fontSize: 15 },
  menuBtn:      { background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: 4 },
  nav:          { flex: 1, padding: '12px 8px', display: 'flex', flexDirection: 'column', gap: 4 },
  navItem:      { display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 8, textDecoration: 'none', transition: 'all 0.15s', fontSize: 14 },
  navLabel:     { fontWeight: 500 },
  logoutBtn:    { display: 'flex', alignItems: 'center', gap: 10, padding: '12px 20px', background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', fontSize: 14, borderTop: '1px solid #1e293b' },
  main:         { flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' },
  topbar:       { background: '#fff', padding: '0 24px', height: 60, display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #e2e8f0', flexShrink: 0 },
  pageTitle:    { fontSize: 16, fontWeight: 600, color: '#1e293b' },
  topbarRight:  { display: 'flex', alignItems: 'center', gap: 16 },
  userBadge:    { display: 'flex', alignItems: 'center', gap: 8 },
  avatar:       { width: 32, height: 32, borderRadius: '50%', background: '#3b82f6', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 13 },
  userName:     { fontSize: 13, fontWeight: 600, color: '#1e293b' },
  userRole:     { fontSize: 11, color: '#64748b', textTransform: 'capitalize' },
  content:      { flex: 1, overflow: 'auto', padding: 24 },
};
