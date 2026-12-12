import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';

const links = [
  { to: '/', label: 'Dashboard', icon: '🏠', end: true },
  { to: '/courses', label: 'Courses', icon: '📚' },
  { to: '/assignments', label: 'Assignments', icon: '📝' },
  { to: '/schedule', label: 'Schedule', icon: '🗓️' },
  { to: '/analytics', label: 'Analytics', icon: '📊' },
  { to: '/profile', label: 'Profile', icon: '👤' },
];

export default function Layout({ user, onLogout }) {
  const name = user.name || 'Student';
  const initials = name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">S</span>
          <span className="brand-name">SmartStudy</span>
        </div>
        <nav className="nav">
          {links.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
              <span className="nav-icon">{l.icon}</span>
              <span className="nav-label">{l.label}</span>
            </NavLink>
          ))}
        </nav>
        <button className="btn btn-ghost logout" onClick={onLogout}>Log out</button>
      </aside>

      <div className="main">
        <header className="topbar">
          <h1 className="welcome">Welcome back, {name.split(' ')[0]} 👋</h1>
          <div className="avatar" title={user.email}>{initials}</div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
