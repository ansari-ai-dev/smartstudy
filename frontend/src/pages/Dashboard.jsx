import React from 'react';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip } from 'chart.js';
import { getCourses, getAssignments } from '../api.js';
import { mockWeeklyHours } from '../mock.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import { daysLeft, dueText } from '../lib.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip);

const loadAll = () => Promise.all([getCourses(), getAssignments()]);

export default function Dashboard() {
  const { data, loading, error, reload } = useFetch(loadAll);

  if (loading) return <Loading label="Loading your dashboard..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [courses, assignments] = data;
  const pending = assignments.filter((a) => a.status !== 'submitted');
  const dueThisWeek = pending.filter((a) => daysLeft(a.due) >= 0 && daysLeft(a.due) <= 7).length;
  const highRisk = pending.filter((a) => a.level === 'high').length;
  const hours = mockWeeklyHours.reduce((s, h) => s + h, 0);
  const avg = courses.length ? Math.round(courses.reduce((s, c) => s + c.progress, 0) / courses.length) : 0;
  const upcoming = [...pending].sort((a, b) => b.risk - a.risk).slice(0, 4);
  const course = (id) => courses.find((c) => c.id === id);

  const chart = {
    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
    datasets: [{ data: mockWeeklyHours, backgroundColor: '#0d9488', borderRadius: 6 }],
  };
  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, title: { display: true, text: 'hours' } } },
  };

  return (
    <div className="page">
      <div className="stats">
        <div className="card stat"><span className="muted">Due this week</span><strong style={{ color: '#0d9488' }}>{dueThisWeek}</strong></div>
        <div className="card stat"><span className="muted">High risk</span><strong style={{ color: '#dc2626' }}>{highRisk}</strong></div>
        <div className="card stat"><span className="muted">Study hours (week)</span><strong style={{ color: '#6366f1' }}>{hours}</strong></div>
        <div className="card stat"><span className="muted">Average progress</span><strong style={{ color: '#16a34a' }}>{avg}%</strong></div>
      </div>

      <div className="two-col">
        <section className="card">
          <h3>Upcoming assignments</h3>
          <p className="muted small">Sorted by risk, highest first</p>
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
          <h3>Study hours this week</h3>
          <div className="chart-box"><Bar data={chart} options={chartOptions} /></div>
        </section>
      </div>

      <section className="card">
        <h3>My courses</h3>
        {courses.length === 0 ? (
          <Empty title="No courses yet" hint="Add your first course on the Courses page." />
        ) : (
          <div className="course-strip">
            {courses.map((c) => (
              <div key={c.id} className="mini-course" style={{ borderColor: c.color }}>
                <strong>{c.name}</strong>
                <div className="bar"><div className="bar-fill" style={{ width: c.progress + '%', background: c.color }} /></div>
                <span className="muted small">{c.progress}% complete</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
