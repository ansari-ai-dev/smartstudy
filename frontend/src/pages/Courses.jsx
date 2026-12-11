import React, { useEffect, useState } from 'react';
import { getCourses, getAssignments } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';

const COLORS = ['#0d9488', '#6366f1', '#f59e0b', '#ec4899', '#0ea5e9'];
const loadAll = () => Promise.all([getCourses(), getAssignments()]);

export default function Courses() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [courses, setCourses] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', code: '', credits: '' });
  const [errors, setErrors] = useState({});

  useEffect(() => { if (data) setCourses(data[0]); }, [data]);

  if (loading) return <Loading label="Loading courses..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const assignments = data[1];
  const openCount = (id) => assignments.filter((a) => a.courseId === id && a.status !== 'submitted').length;
  const set = (f) => (e) => setForm({ ...form, [f]: e.target.value });

  function save() {
    const e = {};
    if (form.name.trim().length < 2) e.name = 'Enter a course name';
    if (form.code.trim().length < 2) e.code = 'Enter a code';
    const credits = Number(form.credits);
    if (!Number.isInteger(credits) || credits < 1 || credits > 10) e.credits = 'Credits must be 1 to 10';
    setErrors(e);
    if (Object.keys(e).length) return;
    const id = Math.max(0, ...courses.map((c) => c.id)) + 1;
    setCourses([...courses, { id, name: form.name.trim(), code: form.code.trim().toUpperCase(), credits, progress: 0, color: COLORS[id % COLORS.length] }]);
    setForm({ name: '', code: '', credits: '' });
    setShowForm(false);
  }

  function remove(id) {
    if (window.confirm('Delete this course?')) setCourses(courses.filter((c) => c.id !== id));
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>Courses</h2>
        <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>{showForm ? 'Cancel' : '+ Add course'}</button>
      </div>

      {showForm && (
        <div className="card form-row">
          <label className="field"><span>Course name</span>
            <input value={form.name} onChange={set('name')} placeholder="e.g. Database Systems" />
            {errors.name && <small className="error">{errors.name}</small>}
          </label>
          <label className="field"><span>Code</span>
            <input value={form.code} onChange={set('code')} placeholder="CS301" />
            {errors.code && <small className="error">{errors.code}</small>}
          </label>
          <label className="field"><span>Credits</span>
            <input value={form.credits} onChange={set('credits')} placeholder="3" />
            {errors.credits && <small className="error">{errors.credits}</small>}
          </label>
          <button className="btn btn-primary" onClick={save}>Save</button>
        </div>
      )}

      {courses.length === 0 ? (
        <div className="card"><Empty title="No courses yet" hint="Add your first course to get started." /></div>
      ) : (
        <div className="grid-2">
          {courses.map((c) => (
            <div key={c.id} className="card course-card" style={{ borderColor: c.color }}>
              <h3>{c.name}</h3>
              <p className="muted small">{c.code} - {c.credits} credits</p>
              <div className="bar"><div className="bar-fill" style={{ width: c.progress + '%', background: c.color }} /></div>
              <p className="muted small">Progress {c.progress}% - {openCount(c.id)} open assignments</p>
              <button className="btn btn-danger-outline" onClick={() => remove(c.id)}>Delete</button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
