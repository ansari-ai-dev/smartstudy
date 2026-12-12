import React from 'react';
import { Doughnut, Line } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement } from 'chart.js';
import { getSummary } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement);

export default function Analytics() {
  const { data: s, loading, error, reload } = useFetch(getSummary);

  if (loading) return <Loading label="Loading analytics..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const dist = s.risk_distribution || { low: 0, medium: 0, high: 0 };
  const distTotal = dist.low + dist.medium + dist.high;
  const weeks = s.study_minutes_per_week || [];
  const anyStudy = weeks.some((w) => w.minutes > 0);

  const doughnut = {
    labels: ['Low', 'Medium', 'High'],
    datasets: [{ data: [dist.low, dist.medium, dist.high], backgroundColor: ['#16a34a', '#f59e0b', '#dc2626'], borderWidth: 0 }],
  };
  const line = {
    labels: weeks.map((w) => w.week_start.slice(5)),
    datasets: [{ data: weeks.map((w) => Math.round((w.minutes / 60) * 10) / 10), borderColor: '#0d9488', backgroundColor: '#0d9488', tension: 0.3 }],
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

      <div className="stats">
        <div className="card stat"><span className="muted">Pending</span><strong style={{ color: '#0d9488' }}>{s.pending}</strong></div>
        <div className="card stat"><span className="muted">Submitted</span><strong style={{ color: '#16a34a' }}>{s.submitted}</strong></div>
        <div className="card stat"><span className="muted">Late rate</span><strong style={{ color: '#f59e0b' }}>{s.late_rate === null ? '-' : Math.round(s.late_rate * 100) + '%'}</strong></div>
        <div className="card stat"><span className="muted">Average score</span><strong style={{ color: '#6366f1' }}>{s.average_score === null ? '-' : s.average_score}</strong></div>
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
          <h3>Study hours per week</h3>
          <p className="muted small">Last 8 weeks</p>
          {!anyStudy ? (
            <Empty title="Not enough data yet" hint="Log study sessions to see your weekly hours." />
          ) : (
            <div className="chart-box"><Line data={line} options={lineOptions} /></div>
          )}
        </section>
      </div>

      <section className="card">
        <h3>Progress per course</h3>
        {(s.per_course || []).length === 0 ? (
          <Empty title="No courses yet" hint="Add a course first." />
        ) : (
          <ul className="list">
            {s.per_course.map((c) => {
              const pct = c.total ? Math.round((c.submitted / c.total) * 100) : 0;
              return (
                <li key={c.course_id} className="list-row course-row">
                  <strong className="course-name">{c.name}</strong>
                  <div className="bar grow"><div className="bar-fill" style={{ width: pct + '%', background: '#0d9488' }} /></div>
                  <span className="pct">{c.submitted}/{c.total}</span>
                  <span className="muted small">{c.average_score === null ? 'No score yet' : 'Avg ' + c.average_score}</span>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
