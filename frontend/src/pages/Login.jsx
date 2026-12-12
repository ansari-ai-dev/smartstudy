import React, { useState } from 'react';
import { login, register } from '../api.js';

export default function Login({ onLogin }) {
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [loading, setLoading] = useState(false);

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  function validate() {
    const e = {};
    if (mode === 'register' && form.name.trim().length < 1) e.name = 'Enter your name';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = 'Enter a valid email address';
    if (mode === 'register') {
      if (form.password.length < 8 || form.password.length > 72) e.password = 'Password must be 8 to 72 characters';
    } else if (!form.password) {
      e.password = 'Enter your password';
    }
    return e;
  }

  async function submit(ev) {
    ev.preventDefault();
    setServerError('');
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setLoading(true);
    try {
      const user = mode === 'login'
        ? await login(form.email.trim(), form.password)
        : await register(form.name.trim(), form.email.trim(), form.password);
      onLogin(user);
    } catch (err) {
      setServerError(err.message || 'Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand">
          <span className="brand-mark">S</span>
          <span className="brand-name">SmartStudy</span>
        </div>
        <h2>{mode === 'login' ? 'Sign in' : 'Create your account'}</h2>
        <p className="muted">Know which assignment is at risk before it is late.</p>

        <div onKeyDown={(e) => e.key === 'Enter' && submit(e)}>
          {mode === 'register' && (
            <label className="field">
              <span>Full name</span>
              <input value={form.name} onChange={set('name')} placeholder="Your name" />
              {errors.name && <small className="error">{errors.name}</small>}
            </label>
          )}
          <label className="field">
            <span>Email</span>
            <input type="email" value={form.email} onChange={set('email')} placeholder="you@university.edu" />
            {errors.email && <small className="error">{errors.email}</small>}
          </label>
          <label className="field">
            <span>Password</span>
            <input type="password" value={form.password} onChange={set('password')} placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'} />
            {errors.password && <small className="error">{errors.password}</small>}
          </label>

          {serverError && <div className="alert">{serverError}</div>}

          <button className="btn btn-primary full" onClick={submit} disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </div>

        <p className="switch">
          {mode === 'login' ? 'New here? ' : 'Already have an account? '}
          <button className="link" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setErrors({}); setServerError(''); }}>
            {mode === 'login' ? 'Create an account' : 'Sign in'}
          </button>
        </p>
      </div>
    </div>
  );
}
