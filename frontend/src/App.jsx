import React, { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import Login from './pages/Login.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Courses from './pages/Courses.jsx';
import Assignments from './pages/Assignments.jsx';
import Schedule from './pages/Schedule.jsx';
import Analytics from './pages/Analytics.jsx';
import Profile from './pages/Profile.jsx';
import { loadUser, clearSession } from './api.js';
import './pages.css';
import './pages2.css';

function RequireAuth({ user, children }) {
  const location = useLocation();
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return children;
}

export default function App() {
  const [user, setUser] = useState(loadUser());

  function logout() {
    clearSession();
    setUser(null);
  }

  // any 401 from the API signs the user out
  useEffect(() => {
    const onUnauthorized = () => logout();
    window.addEventListener('ss-unauthorized', onUnauthorized);
    return () => window.removeEventListener('ss-unauthorized', onUnauthorized);
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login onLogin={setUser} />} />
        <Route element={<RequireAuth user={user}><Layout user={user || {}} onLogout={logout} /></RequireAuth>}>
          <Route index element={<Dashboard />} />
          <Route path="courses" element={<Courses />} />
          <Route path="assignments" element={<Assignments />} />
          <Route path="schedule" element={<Schedule />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="profile" element={<Profile user={user || {}} onUserChange={setUser} onLogout={logout} />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
