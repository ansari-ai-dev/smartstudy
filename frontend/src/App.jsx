import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import Login from './pages/Login.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Courses from './pages/Courses.jsx';
import Assignments from './pages/Assignments.jsx';
import { loadUser, clearSession } from './api.js';
import './pages.css';

function Placeholder({ title }) {
  return (
    <div className="card">
      <h2>{title}</h2>
      <p className="muted">This page is coming next.</p>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(loadUser());

  function logout() {
    clearSession();
    setUser(null);
  }

  if (!user) return <Login onLogin={setUser} />;

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout user={user} onLogout={logout} />}>
          <Route index element={<Dashboard />} />
          <Route path="courses" element={<Courses />} />
          <Route path="assignments" element={<Assignments />} />
          <Route path="schedule" element={<Placeholder title="Schedule" />} />
          <Route path="analytics" element={<Placeholder title="Analytics" />} />
          <Route path="profile" element={<Placeholder title="Profile" />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
