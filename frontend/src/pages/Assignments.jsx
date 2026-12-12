import React, { useState } from 'react';
import { getCourses, getAssignmentsWithRisk, createAssignment, deleteAssignment, submitAssignment } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import { dueText, formatDue } from '../lib.js';

const loadAll = () => Promise.all([getCourses(), getAssignmentsWithRisk()]);
const FILTERS = [['all', 'All'], ['high', 'High risk'], ['medium', 'Medium'], ['low', 'Low'], ['submitted', 'Submitted']];
const EMPTY = { courseId: '', title: '', due: '', weight: '10', estimatedHours: '' };

export default function Assignments() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [filter, setFilter] = useState('all');
  const [query, setQuery] = useState('');
  const [openId, setOpenId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [busy, setBusy] = useState(false);

  if (loading) return <Loading label="Loading assignments and risk..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, items] = data;
  const courseName = (id) => courses.find((c) => c.id === id)?.name || 'Unknown';
  const set = (f) => (e) => setForm({ ...form, [f]: e.target.value });

  const visible = items
    .filter((a) => (filter === 'all' ? true : filter === 'submitted' ? a.status === 'submitted' : a.status !== 'submitted' && a.level === filter))
    .filter((a) => (a.title + ' ' + courseName(a.courseId)).toLowerCase().includes(query.toLowerCase()))
    .sort((a, b) => (a.status === 'submitted') - (b.status === 'submitted') || (b.risk ?? -1) - (a.risk ?? -1) || new Date(a.due) - new Date(b.due));

  async function save() {
    const e = {};
    if (!form.courseId) e.courseId = 'Choose a course';
    if (form.title.trim().length < 1) e.title = 'Enter a title';
    if (!form.due) e.due = 'Choose a due date';
    const w = Number(form.weight);
    if (form.weight === '' || Number.isNaN(w) || w < 0 || w > 100) e.weight = 'Weight must be 0 to 100';
    if (form.estimatedHours !== '' && (Number(form.estimatedHours) <= 0 || Number(form.estimatedHours) > 200)) e.estimatedHours = 'Hours must be above 0 and up to 200';
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true); setApiError('');
    try {
      await createAssignment({ ...form, title: form.title.trim(), due: new Date(form.due).toISOString() });
      setForm(EMPTY); setShowForm(false);
      reload();
    } catch (err) {
      setApiError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function markSubmitted(a) {
    setApiError('');
    try { await submitAssignment(a.id); reload(); } catch (err) { setApiError(err.message); }
  }

  async function remove(a) {
    if (!window.confirm('Delete "' + a.title + '"?')) return;
    setApiError('');
    try { await deleteAssignment(a.id); reload(); } catch (err) { setApiError(err.message); }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>Assignments</h2>
        <div className="head-actions">
          <input className="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by title or course" />
          <button className="btn btn-primary" onClick={() => { setShowForm(!showForm); setErrors({}); setApiError(''); }}>{showForm ? 'Cancel' : '+ Add assignment'}</button>
        </div>
      </div>

      {apiError && !showForm && <div className="alert">{apiError}</div>}

      {showForm && (
        <div className="card form-row">
          <label className="field"><span>Course</span>
            <select className="select" value={form.courseId} onChange={set('courseId')}>
              <option value="">Choose...</option>
              {courses.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            {errors.courseId && <small className="error">{errors.courseId}</small>}
          </label>
          <label className="field"><span>Title</span>
            <input value={form.title} onChange={set('title')} placeholder="e.g. ER diagram" />
            {errors.title && <small className="error">{errors.title}</small>}
          </label>
          <label className="field"><span>Due</span>
            <input type="datetime-local" value={form.due} onChange={set('due')} />
            {errors.due && <small className="error">{errors.due}</small>}
          </label>
          <label className="field"><span>Weight (%)</span>
            <input value={form.weight} onChange={set('weight')} />
            {errors.weight && <small className="error">{errors.weight}</small>}
          </label>
          <label className="field"><span>Estimated hours</span>
            <input value={form.estimatedHours} onChange={set('estimatedHours')} placeholder="optional" />
            {errors.estimatedHours && <small className="error">{errors.estimatedHours}</small>}
          </label>
          <button className="btn btn-primary" onClick={save} disabled={busy}>{busy ? 'Saving...' : 'Save'}</button>
          {apiError && <div className="alert full-row">{apiError}</div>}
        </div>
      )}

      <div className="tabs">
        {FILTERS.map(([key, label]) => (
          <button key={key} className={'tab' + (filter === key ? ' tab-active' : '')} onClick={() => setFilter(key)}>{label}</button>
        ))}
      </div>

      <div className="card table-wrap">
        {visible.length === 0 ? (
          <Empty title="No assignments found" hint={items.length === 0 ? 'Add your first assignment to see its risk.' : 'Try another filter or search term.'} />
        ) : (
          <table className="table">
            <thead>
              <tr><th>Assignment</th><th>Course</th><th>Due</th><th>Weight</th><th>Risk</th><th /></tr>
            </thead>
            <tbody>
              {visible.map((a) => (
                <React.Fragment key={a.id}>
                  <tr>
                    <td><strong>{a.title}</strong></td>
                    <td>{courseName(a.courseId)}</td>
                    <td>{formatDue(a.due)}<div className="muted small">{dueText(a)}</div></td>
                    <td>{a.weight}%</td>
                    <td>{a.status === 'submitted' ? <span className="muted small">Submitted</span> : <RiskBadge level={a.level} risk={a.risk} />}</td>
                    <td><div className="actions-inner">
                      {a.status !== 'submitted' && <button className="btn btn-outline" onClick={() => setOpenId(openId === a.id ? null : a.id)}>{openId === a.id ? 'Hide' : 'Why?'}</button>}
                      {a.status !== 'submitted' && <button className="btn btn-outline" onClick={() => markSubmitted(a)}>Mark submitted</button>}
                      <button className="btn btn-danger-outline" onClick={() => remove(a)}>Delete</button>
                    </div></td>
                  </tr>
                  {openId === a.id && (
                    <tr className="reason-row">
                      <td colSpan={6}>
                        {a.riskError ? (
                          <p className="small">{a.riskError}</p>
                        ) : (
                          <>
                            <strong>{a.level ? 'Why is it ' + a.level + ' risk?' : 'Risk'}</strong>
                            {a.reasons.length === 0 ? (
                              <p className="muted small">No risk factors for this assignment.</p>
                            ) : (
                              <ul>{a.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
                            )}
                          </>
                        )}
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
