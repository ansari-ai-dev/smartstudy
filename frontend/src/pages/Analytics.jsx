import React from 'react';
import { Doughnut, Line } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement } from 'chart.js';
import { getCourses, getAssignments, getWeeklyTotals } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement);

const loadAll = () => Promise.all([getCourses(), getAssignments(), getWeeklyTotals()]);

function levelOf(risk) {
  if (risk >= 0.6) return 'high';
  if (risk >= 0.3) return 'medium';
  return 'low';
}

export default function Analytics() {
  const { data, loading, error, reload } = useFetch(loadAll);

  if (loading) return <Loading label="Loading analytics..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, assignments, totals] = data;
  const pending = assignments.filter((a) => a.status !== 'submitted');
  const counts = ['low', 'medium', 'high'].map((l) => pending.filter((a) => a.level === l).length);

  const doughnut = {
    labels: ['Low', 'Medium', 'High'],
    datasets: [{ data: counts, backgroundColor: ['#16a34a', '#f59e0b', '#dc2626'], borderWidth: 0 }],
  };
  const line = {
    labels: totals.map((_, i) => 'W' + (i + 1)),
    datasets: [{ data: totals, borderColor: '#0d9488', backgroundColor: '#0d9488', tension: 0.3 }],
  };
  const lineOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, title: { display: true, text: 'hours' } } },
  };
  const doughnutOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, cutout: '62%' };

  return (
    <div className="page">
      <h2>Analytics</h2>

      <div className="two-col even">
        <section className="card">
          <h3>Risk distribution</h3>
          <p className="muted small">Pending assignments by risk level</p>
          {pending.length === 0 ? (
            <Empty title="No pending assignments" hint="Nothing to analyse yet." />
          ) : (
            <div className="chart-box"><Doughnut data={doughnut} options={doughnutOptions} /></div>
          )}
        </section>

        <section className="card">
          <h3>Study hours per week</h3>
          {totals.length === 0 ? (
            <Empty title="Not enough data yet" hint="Study hours will appear after your first week." />
          ) : (
            <div className="chart-box"><Line data={line} options={lineOptions} /></div>
          )}
        </section>
      </div>

      <section className="card">
        <h3>Progress and risk per course</h3>
        {courses.length === 0 ? (
          <Empty title="No courses yet" hint="Add a course first." />
        ) : (
          <ul className="list">
            {courses.map((c) => {
              const mine = pending.filter((a) => a.courseId === c.id);
              const avg = mine.length ? mine.reduce((s, a) => s + a.risk, 0) / mine.length : 0;
              return (
                <li key={c.id} className="list-row course-row">
                  <strong className="course-name">{c.name}</strong>
                  <div className="bar grow"><div className="bar-fill" style={{ width: c.progress + '%', background: c.color }} /></div>
                  <span className="pct">{c.progress}%</span>
                  {mine.length ? <RiskBadge level={levelOf(avg)} risk={avg} /> : <span className="muted small">No pending</span>}
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
