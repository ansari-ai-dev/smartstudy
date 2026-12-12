import React from 'react';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip } from 'chart.js';
import { getCourses, getAssignmentsWithRisk, getSummary } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import { dueText } from '../lib.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip);

const loadAll = () => Promise.all([getCourses(), getAssignmentsWithRisk(), getSummary()]);

export default function Dashboard() {
  const { data, loading, error, reload } = useFetch(loadAll);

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

  const chart = {
    labels: weeks.map((w) => w.week_start.slice(5)),
    datasets: [{ data: weeks.map((w) => Math.round((w.minutes / 60) * 10) / 10), backgroundColor: '#0d9488', borderRadius: 6 }],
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
        <div className="card stat"><span className="muted">Due this week</span><strong style={{ color: '#0d9488' }}>{summary.due_this_week}</strong></div>
        <div className="card stat"><span className="muted">High risk</span><strong style={{ color: '#dc2626' }}>{summary.high_risk}</strong></div>
        <div className="card stat"><span className="muted">Study hours (this week)</span><strong style={{ color: '#6366f1' }}>{Math.round((lastWeek / 60) * 10) / 10}</strong></div>
        <div className="card stat"><span className="muted">Submitted</span><strong style={{ color: '#16a34a' }}>{summary.submitted} of {summary.submitted + summary.pending}</strong></div>
      </div>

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
  );
}
