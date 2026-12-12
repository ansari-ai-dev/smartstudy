import React, { useState } from 'react';
import { getCourses, getAssignments, createCourse, updateCourse, deleteCourse } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';

const loadAll = () => Promise.all([getCourses(), getAssignments()]);
const EMPTY = { name: '', code: '', startDate: '', endDate: '' };

export default function Courses() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [busy, setBusy] = useState(false);

  if (loading) return <Loading label="Loading courses..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, assignments] = data;
  const stats = (id) => {
    const mine = assignments.filter((a) => a.courseId === id);
    const done = mine.filter((a) => a.status === 'submitted').length;
    return { total: mine.length, done, open: mine.length - done, progress: mine.length ? Math.round((done / mine.length) * 100) : 0 };
  };
  const set = (f) => (e) => setForm({ ...form, [f]: e.target.value });

  function openNew() {
    setEditingId(null); setForm(EMPTY); setErrors({}); setApiError(''); setShowForm(!showForm || editingId !== null);
  }
  function openEdit(c) {
    setEditingId(c.id);
    setForm({ name: c.name, code: c.code, startDate: c.startDate, endDate: c.endDate });
    setErrors({}); setApiError(''); setShowForm(true);
  }

  async function save() {
    const e = {};
    if (form.name.trim().length < 1) e.name = 'Enter a course name';
    if (form.startDate && form.endDate && form.endDate < form.startDate) e.endDate = 'End date must not be before start date';
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true); setApiError('');
    try {
      const body = { ...form, name: form.name.trim(), code: form.code.trim() };
      if (editingId) await updateCourse(editingId, body); else await createCourse(body);
      setShowForm(false); setEditingId(null); setForm(EMPTY);
      reload();
    } catch (err) {
      setApiError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(c) {
    if (!window.confirm('Delete "' + c.name + '" and its assignments?')) return;
    try { await deleteCourse(c.id); reload(); } catch (err) { setApiError(err.message); }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>Courses</h2>
        <button className="btn btn-primary" onClick={openNew}>{showForm && editingId === null ? 'Cancel' : '+ Add course'}</button>
      </div>

      {apiError && !showForm && <div className="alert">{apiError}</div>}

      {showForm && (
        <div className="card form-row">
          <label className="field"><span>Course name</span>
            <input value={form.name} onChange={set('name')} placeholder="e.g. Database Systems" />
            {errors.name && <small className="error">{errors.name}</small>}
          </label>
          <label className="field"><span>Code (optional)</span>
            <input value={form.code} onChange={set('code')} placeholder="CS301" />
          </label>
          <label className="field"><span>Start date</span>
            <input type="date" value={form.startDate} onChange={set('startDate')} />
          </label>
          <label className="field"><span>End date</span>
            <input type="date" value={form.endDate} onChange={set('endDate')} />
            {errors.endDate && <small className="error">{errors.endDate}</small>}
          </label>
          <button className="btn btn-primary" onClick={save} disabled={busy}>{busy ? 'Saving...' : editingId ? 'Save changes' : 'Save'}</button>
          {apiError && <div className="alert full-row">{apiError}</div>}
        </div>
      )}

      {courses.length === 0 ? (
        <div className="card"><Empty title="No courses yet" hint="Add your first course to get started." /></div>
      ) : (
        <div className="grid-2">
          {courses.map((c) => {
            const s = stats(c.id);
            return (
              <div key={c.id} className="card course-card" style={{ borderColor: c.color }}>
                <h3>{c.name}</h3>
                <p className="muted small">
                  {c.code || 'No code'}
                  {c.startDate && ' - ' + c.startDate}{c.endDate && ' to ' + c.endDate}
                </p>
                <div className="bar"><div className="bar-fill" style={{ width: s.progress + '%', background: c.color }} /></div>
                <p className="muted small">{s.done} of {s.total} submitted - {s.open} open assignments</p>
                <div className="actions-inner">
                  <button className="btn btn-outline" onClick={() => openEdit(c)}>Edit</button>
                  <button className="btn btn-danger-outline" onClick={() => remove(c)}>Delete</button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
