import React, { useEffect, useState } from 'react';
import { getCourses, getAssignments, getSchedule } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import { daysLeft } from '../lib.js';

const loadAll = () => Promise.all([getCourses(), getAssignments(), getSchedule()]);
const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const PER_DAY = { high: 2, medium: 1.5, low: 1 };

function endTime(start, hours) {
  const [h, m] = start.split(':').map(Number);
  const total = h * 60 + m + hours * 60;
  const eh = String(Math.floor(total / 60) % 24).padStart(2, '0');
  const em = String(total % 60).padStart(2, '0');
  return eh + ':' + em;
}

export default function Schedule() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [blocks, setBlocks] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ courseId: '', day: '0', start: '18:00', hours: '1' });
  const [formError, setFormError] = useState('');

  useEffect(() => { if (data) setBlocks(data[2]); }, [data]);

  if (loading) return <Loading label="Loading your schedule..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, assignments] = data;
  const course = (id) => courses.find((c) => c.id === id);
  const set = (f) => (e) => setForm({ ...form, [f]: e.target.value });

  const plan = assignments
    .filter((a) => a.status !== 'submitted')
    .sort((a, b) => b.risk - a.risk)
    .slice(0, 3);

  function addBlock() {
    if (!form.courseId) { setFormError('Choose a course'); return; }
    if (!form.start) { setFormError('Choose a start time'); return; }
    setFormError('');
    const id = Math.max(0, ...blocks.map((b) => b.id)) + 1;
    setBlocks([...blocks, { id, courseId: Number(form.courseId), day: Number(form.day), start: form.start, hours: Number(form.hours) }]);
    setShowForm(false);
  }

  function removeBlock(id) {
    if (window.confirm('Remove this study block?')) setBlocks(blocks.filter((b) => b.id !== id));
  }

  const totalHours = blocks.reduce((s, b) => s + b.hours, 0);

  return (
    <div className="page">
      <div className="page-head">
        <h2>Schedule</h2>
        <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>{showForm ? 'Cancel' : '+ Study block'}</button>
      </div>

      {showForm && (
        <div className="card form-row">
          <label className="field"><span>Course</span>
            <select className="select" value={form.courseId} onChange={set('courseId')}>
              <option value="">Choose...</option>
              {courses.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label className="field"><span>Day</span>
            <select className="select" value={form.day} onChange={set('day')}>
              {DAYS.map((d, i) => <option key={d} value={i}>{d}</option>)}
            </select>
          </label>
          <label className="field"><span>Start</span>
            <input type="time" value={form.start} onChange={set('start')} />
          </label>
          <label className="field"><span>Hours</span>
            <select className="select" value={form.hours} onChange={set('hours')}>
              {[1, 2, 3, 4].map((h) => <option key={h} value={h}>{h}</option>)}
            </select>
          </label>
          <button className="btn btn-primary" onClick={addBlock}>Save</button>
          {formError && <small className="error full-row">{formError}</small>}
        </div>
      )}

      <div className="schedule-layout">
        <section className="card">
          <h3>This week <span className="muted small">({totalHours} study hours planned)</span></h3>
          {blocks.length === 0 ? (
            <Empty title="No study blocks yet" hint="Add a block to plan your week." />
          ) : (
            <div className="week">
              {DAYS.map((d, i) => (
                <div key={d} className="day-col">
                  <div className="day-name">{d}</div>
                  {blocks.filter((b) => b.day === i).sort((a, b) => a.start.localeCompare(b.start)).map((b) => (
                    <button key={b.id} className="block" style={{ borderColor: course(b.courseId)?.color, background: (course(b.courseId)?.color || '#0d9488') + '22' }} onClick={() => removeBlock(b.id)} title="Click to remove">
                      <strong>{course(b.courseId)?.code || '?'}</strong>
                      <span>{b.start} - {endTime(b.start, b.hours)}</span>
                    </button>
                  ))}
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="card">
          <h3>Suggested plan</h3>
          <p className="muted small">Based on risk and due dates</p>
          {plan.length === 0 ? (
            <Empty title="Nothing to plan" hint="No pending assignments." />
          ) : (
            <ul className="list">
              {plan.map((a) => (
                <li key={a.id} className="plan-item">
                  <strong>{a.title}</strong>
                  <span className="muted small">{course(a.courseId)?.name}</span>
                  <span className="small">Study {PER_DAY[a.level]} h per day, {Math.max(daysLeft(a.due), 0)} days left</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
