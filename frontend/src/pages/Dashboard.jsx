import React, { useState } from 'react';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend } from 'chart.js';
import { getCourses, getAssignmentsWithRisk, getSummary, createStudySession } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import { dueText } from '../lib.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

const todayISO = () => {
  const t = new Date();
  return t.getFullYear() + '-' + String(t.getMonth() + 1).padStart(2, '0') + '-' + String(t.getDate()).padStart(2, '0');
};

const loadAll = () => Promise.all([getCourses(), getAssignmentsWithRisk(), getSummary()]);

export default function Dashboard() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [log, setLog] = useState({ courseId: '', date: todayISO(), minutes: '60', notes: '' });
  const [logErrors, setLogErrors] = useState({});
  const [logMsg, setLogMsg] = useState('');
  const [logBusy, setLogBusy] = useState(false);

  if (loading) return <Loading label="Loading your dashboard..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, assignments, summary] = data;
  const weeks = summary.study_minutes_per_week || [];
  const lastWeek = weeks.length ? weeks[weeks.length - 1].minutes : 0;
  const upcoming = assignments
    .filter((a) => a.status !== 'submitted')
    .sort((a, b) => (b.risk ?? -1) - (a.risk ?? -1) || new Date(a.due) - new Date(b.due))
    .slice(0, 4);
  const course = (id) => courses.find((c) => c.id === id);
  const progress = (id) => {
    const mine = assignments.filter((a) => a.courseId === id);
    return mine.length ? Math.round((mine.filter((a) => a.status === 'submitted').length / mine.length) * 100) : 0;
  };

  const setL = (f) => (e) => { setLog({ ...log, [f]: e.target.value }); setLogMsg(''); };

  async function saveLog() {
    const e = {};
    if (!log.courseId) e.courseId = 'Choose a course';
    if (!log.date) e.date = 'Choose a date';
    const m = Number(log.minutes);
    if (!Number.isInteger(m) || m < 1 || m > 1440) e.minutes = 'Minutes must be 1 to 1440';
    setLogErrors(e);
    setLogMsg('');
    if (Object.keys(e).length) return;
    setLogBusy(true);
    try {
      await createStudySession(log);
      setLog({ ...log, notes: '' });
      setLogMsg('Study session saved');
      reload();
    } catch (err) {
      setLogErrors({ form: err.message });
    } finally {
      setLogBusy(false);
    }
  }

  const chart = {
    labels: weeks.map((w) => w.week_start.slice(5)),
    datasets: [{ data: weeks.map((w) => Math.round((w.minutes / 60) * 10) / 10), backgroundColor: '#0d9488', borderRadius: 6 }],
  };
  const dist = summary.risk_distribution || { low: 0, medium: 0, high: 0 };
  const distTotal = dist.low + dist.medium + dist.high;
  const doughnut = {
    labels: ['Low', 'Medium', 'High'],
    datasets: [{ data: [dist.low, dist.medium, dist.high], backgroundColor: ['#16a34a', '#f59e0b', '#dc2626'], borderWidth: 0 }],
  };
  const doughnutOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, cutout: '62%' };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, title: { display: true, text: 'hours' } } },
  };

  return (
    <div className="page">
      <div className="stats">
        <div className="card stat"><span className="muted">Due this week</span><strong style={{ color: '#0d9488' }}>{summary.due_this_week}</strong></div>
        <div className="card stat"><span className="muted">High risk</span><strong style={{ color: '#dc2626' }}>{summary.high_risk}</strong></div>
        <div className="card stat"><span className="muted">Study hours (this week)</span><strong style={{ color: '#6366f1' }}>{Math.round((lastWeek / 60) * 10) / 10}</strong></div>
        <div className="card stat"><span className="muted">Submitted</span><strong style={{ color: '#16a34a' }}>{summary.submitted} of {summary.submitted + summary.pending}</strong></div>
      </div>


      <section className="card">
        <h3>Log a study session</h3>
        {courses.length === 0 ? (
          <p className="muted small">Add a course first, then log your study time here.</p>
        ) : (
          <div className="form-row spaced-top">
            <label className="field"><span>Course</span>
              <select className="select" value={log.courseId} onChange={setL('courseId')}>
                <option value="">Choose...</option>
                {courses.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
              {logErrors.courseId && <small className="error">{logErrors.courseId}</small>}
            </label>
            <label className="field"><span>Date</span>
              <input type="date" value={log.date} max={todayISO()} onChange={setL('date')} />
              {logErrors.date && <small className="error">{logErrors.date}</small>}
            </label>
            <label className="field"><span>Minutes</span>
              <input value={log.minutes} onChange={setL('minutes')} />
              {logErrors.minutes && <small className="error">{logErrors.minutes}</small>}
            </label>
            <label className="field"><span>Notes (optional)</span>
              <input value={log.notes} onChange={setL('notes')} placeholder="What did you study?" />
            </label>
            <button className="btn btn-primary" onClick={saveLog} disabled={logBusy}>{logBusy ? 'Saving...' : 'Save'}</button>
            {logErrors.form && <div className="alert full-row">{logErrors.form}</div>}
            {logMsg && <div className="notice full-row">{logMsg}</div>}
          </div>
        )}
      </section>

      <div className="two-col">
        <section className="card">
          <h3>Upcoming assignments</h3>
          <p className="muted small">Highest risk first</p>
          {upcoming.length === 0 ? (
            <Empty title="Nothing due" hint="You have no pending assignments." />
          ) : (
            <ul className="list">
              {upcoming.map((a) => (
                <li key={a.id} className="list-row">
                  <div>
                    <strong>{a.title}</strong>
                    <div className="muted small">{course(a.courseId)?.name} - {dueText(a)}</div>
                  </div>
                  <RiskBadge level={a.level} risk={a.risk} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h3>Study hours per week</h3>
          <div className="chart-box"><Bar data={chart} options={chartOptions} /></div>
        </section>
      </div>

      <div className="two-col even">
      <section className="card">
        <h3>Risk distribution</h3>
        <p className="muted small">Pending assignments by risk level</p>
        {distTotal === 0 ? (
          <Empty title="No predictions yet" hint="Risk levels appear once your assignments have predictions." />
        ) : (
          <div className="chart-box"><Doughnut data={doughnut} options={doughnutOptions} /></div>
        )}
      </section>

      <section className="card">
        <h3>My courses</h3>
        {courses.length === 0 ? (
          <Empty title="No courses yet" hint="Add your first course on the Courses page." />
        ) : (
          <div className="course-strip">
            {courses.map((c) => (
              <div key={c.id} className="mini-course" style={{ borderColor: c.color }}>
                <strong>{c.name}</strong>
                <div className="bar"><div className="bar-fill" style={{ width: progress(c.id) + '%', background: c.color }} /></div>
                <span className="muted small">{progress(c.id)}% submitted</span>
              </div>
            ))}
          </div>
        )}
      </section>
      </div>
    </div>
  );
}
