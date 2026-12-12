import React, { useState } from 'react';
import { updateProfile } from '../api.js';

export default function Profile({ user, onUserChange, onLogout }) {
  const [form, setForm] = useState({ name: user.name || '', program: user.program || '' });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState('');

  const set = (f) => (e) => { setForm({ ...form, [f]: e.target.value }); setSaved(''); };

  async function save() {
    const e = {};
    if (form.name.trim().length < 1) e.name = 'Enter your name';
    if (form.name.length > 100) e.name = 'Name is too long (100 characters at most)';
    if (form.program.length > 150) e.program = 'Program is too long (150 characters at most)';
    setErrors(e);
    if (Object.keys(e).length) return;
    setSaving(true);
    try {
      const updated = await updateProfile({ name: form.name.trim(), program: form.program.trim() });
      onUserChange(updated);
      setSaved('Profile saved');
    } catch (err) {
      setErrors({ form: err.message || 'Could not save your profile' });
    } finally {
      setSaving(false);
    }
  }

  const initials = (user.name || 'S').split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="page">
      <h2>Profile</h2>

      <section className="card profile-card">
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
          {errors.program && <small className="error">{errors.program}</small>}
        </label>
        <label className="field"><span>Email (cannot be changed)</span>
          <input className="readonly" value={user.email || ''} readOnly />
        </label>

        {errors.form && <div className="alert">{errors.form}</div>}
        {saved && <div className="notice">{saved}</div>}
        <button className="btn btn-primary spaced" onClick={save} disabled={saving}>{saving ? 'Saving...' : 'Save changes'}</button>
      </section>

      <div>
        <button className="btn btn-danger-solid" onClick={onLogout}>Log out</button>
      </div>
    </div>
  );
}
