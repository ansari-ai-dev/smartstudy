import React, { useState } from 'react';
import { updateProfile, changePassword } from '../api.js';

export default function Profile({ user, onUserChange, onLogout }) {
  const [form, setForm] = useState({ name: user.name, program: user.program || '', email: user.email });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState('');

  const [pw, setPw] = useState({ current: '', next: '' });
  const [pwErrors, setPwErrors] = useState({});
  const [pwMessage, setPwMessage] = useState({ type: '', text: '' });
  const [pwBusy, setPwBusy] = useState(false);

  const set = (f) => (e) => { setForm({ ...form, [f]: e.target.value }); setSaved(''); };
  const setP = (f) => (e) => { setPw({ ...pw, [f]: e.target.value }); setPwMessage({ type: '', text: '' }); };

  async function save() {
    const e = {};
    if (form.name.trim().length < 2) e.name = 'Enter your name';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = 'Enter a valid email address';
    setErrors(e);
    if (Object.keys(e).length) return;
    setSaving(true);
    try {
      const updated = await updateProfile({ ...user, name: form.name.trim(), program: form.program.trim(), email: form.email.trim() });
      onUserChange(updated);
      setSaved('Profile saved');
    } catch (err) {
      setErrors({ form: err.message || 'Could not save your profile' });
    } finally {
      setSaving(false);
    }
  }

  async function updatePassword() {
    const e = {};
    if (pw.current.length < 6) e.current = 'Enter your current password';
    if (pw.next.length < 6) e.next = 'New password must be at least 6 characters';
    else if (pw.next === pw.current) e.next = 'New password must be different';
    setPwErrors(e);
    if (Object.keys(e).length) return;
    setPwBusy(true);
    try {
      await changePassword(pw.current, pw.next);
      setPw({ current: '', next: '' });
      setPwMessage({ type: 'ok', text: 'Password updated' });
    } catch (err) {
      setPwMessage({ type: 'error', text: err.message || 'Could not update password' });
    } finally {
      setPwBusy(false);
    }
  }

  const initials = user.name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="page">
      <h2>Profile</h2>

      <div className="two-col even">
        <section className="card">
          <div className="profile-head">
            <div className="avatar big">{initials}</div>
            <div>
              <h3>{user.name}</h3>
              <p className="muted small">{user.email}</p>
            </div>
          </div>

          <label className="field"><span>Full name</span>
            <input value={form.name} onChange={set('name')} />
            {errors.name && <small className="error">{errors.name}</small>}
          </label>
          <label className="field"><span>Program</span>
            <input value={form.program} onChange={set('program')} placeholder="e.g. Software Engineering" />
          </label>
          <label className="field"><span>Email</span>
            <input type="email" value={form.email} onChange={set('email')} />
            {errors.email && <small className="error">{errors.email}</small>}
          </label>

          {errors.form && <div className="alert">{errors.form}</div>}
          {saved && <div className="notice">{saved}</div>}
          <button className="btn btn-primary spaced" onClick={save} disabled={saving}>{saving ? 'Saving...' : 'Save changes'}</button>
        </section>

        <section className="card">
          <h3>Change password</h3>
          <label className="field"><span>Current password</span>
            <input type="password" value={pw.current} onChange={setP('current')} />
            {pwErrors.current && <small className="error">{pwErrors.current}</small>}
          </label>
          <label className="field"><span>New password</span>
            <input type="password" value={pw.next} onChange={setP('next')} />
            {pwErrors.next && <small className="error">{pwErrors.next}</small>}
          </label>
          {pwMessage.type === 'error' && <div className="alert">{pwMessage.text}</div>}
          {pwMessage.type === 'ok' && <div className="notice">{pwMessage.text}</div>}
          <button className="btn btn-primary spaced" onClick={updatePassword} disabled={pwBusy}>{pwBusy ? 'Updating...' : 'Update password'}</button>
        </section>
      </div>

      <div>
        <button className="btn btn-danger-solid" onClick={onLogout}>Log out</button>
      </div>
    </div>
  );
}
