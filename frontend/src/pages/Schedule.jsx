import React, { useEffect, useState } from 'react';
import { getCourses, getAssignments, getSchedule, generateSchedule } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';

const loadAll = () => Promise.all([getSchedule(), getAssignments(), getCourses()]);

function dayLabel(iso) {
  return new Date(iso + 'T00:00:00').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
}
function hoursText(min) {
  const h = Math.floor(min / 60);
  const m = min % 60;
  return (h ? h + ' h ' : '') + (m ? m + ' min' : h ? '' : '0 min');
}

export default function Schedule() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [plan, setPlan] = useState({ blocks: [], warnings: [], mock: false });
  const [daily, setDaily] = useState('180');
  const [dailyError, setDailyError] = useState('');
  const [busy, setBusy] = useState(false);
  const [apiError, setApiError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => { if (data) setPlan({ mock: false, ...data[0] }); }, [data]);

  if (loading) return <Loading label="Loading your schedule..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const [, assignments, courses] = data;
  const withCourse = assignments.map((a) => ({ ...a, courseName: courses.find((c) => c.id === a.courseId)?.name || '' }));
  const pendingCount = assignments.filter((a) => a.status !== 'submitted').length;
  const byId = (id) => withCourse.find((a) => a.id === id);

  async function generate() {
    const n = Number(daily);
    if (!Number.isInteger(n) || n < 30 || n > 720) { setDailyError('Daily minutes must be 30 to 720'); return; }
    setDailyError(''); setApiError(''); setNotice(''); setBusy(true);
    try {
      const result = await generateSchedule(n, withCourse);
      setPlan(result);
      setNotice(result.blocks.length ? 'Plan updated.' : 'Nothing to plan: you have no pending assignments.');
    } catch (err) {
      setApiError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const days = {};
  plan.blocks.forEach((b) => { (days[b.planned_date] = days[b.planned_date] || []).push(b); });
  const dates = Object.keys(days).sort();
  const totalMinutes = plan.blocks.reduce((s, b) => s + b.minutes, 0);

  return (
    <div className="page">
      <div className="page-head">
        <h2>Schedule</h2>
        <div className="head-actions">
          <label className="inline-field">
            <span className="muted small">Max minutes per day</span>
            <input className="narrow" value={daily} onChange={(e) => setDaily(e.target.value)} />
          </label>
          <button className="btn btn-primary" onClick={generate} disabled={busy}>{busy ? 'Planning...' : 'Generate plan'}</button>
        </div>
      </div>
      {dailyError && <small className="error">{dailyError}</small>}
      {apiError && <div className="alert">{apiError}</div>}
      {notice && <div className="notice">{notice}</div>}
      {plan.mock && <div className="mock-note">Demo mode: this plan is calculated in the browser until the schedule endpoint is connected.</div>}

      <section className="card">
        <h3>Study plan <span className="muted small">({hoursText(totalMinutes)} planned)</span></h3>
        {plan.warnings.length > 0 && (
          <ul className="warn-list">{plan.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        )}
        {dates.length === 0 ? (
          pendingCount === 0
            ? <Empty title="Nothing to plan" hint="Add an assignment first, then press Generate plan." />
            : <Empty title="No plan yet" hint="Press Generate plan to schedule your pending assignments." />
        ) : (
          <div className="day-list">
            {dates.map((d) => (
              <div key={d} className="day-row">
                <div className="day-label">{dayLabel(d)}</div>
                <div className="day-blocks">
                  {days[d].map((b, i) => {
                    const a = byId(b.assignment_id);
                    return (
                      <div key={d + i} className="plan-block">
                        <strong>{b.title || a?.title || 'Assignment ' + b.assignment_id}</strong>
                        <span className="muted">{b.course_name || a?.courseName}</span>
                        <span>{hoursText(b.minutes)}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
