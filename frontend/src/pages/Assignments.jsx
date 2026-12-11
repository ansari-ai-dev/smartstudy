import React, { useEffect, useState } from 'react';
import { getCourses, getAssignments } from '../api.js';
import { useFetch } from '../useFetch.js';
import { Loading, ErrorBox, Empty } from '../components/Status.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import { dueText, formatDue } from '../lib.js';

const loadAll = () => Promise.all([getCourses(), getAssignments()]);
const FILTERS = [['all', 'All'], ['high', 'High risk'], ['medium', 'Medium'], ['low', 'Low'], ['submitted', 'Submitted']];

export default function Assignments() {
  const { data, loading, error, reload } = useFetch(loadAll);
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState('all');
  const [query, setQuery] = useState('');
  const [openId, setOpenId] = useState(null);

  useEffect(() => { if (data) setItems(data[1]); }, [data]);

  if (loading) return <Loading label="Loading assignments..." />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const courses = data[0];
  const courseName = (id) => courses.find((c) => c.id === id)?.name || 'Unknown';

  const visible = items
    .filter((a) => (filter === 'all' ? true : filter === 'submitted' ? a.status === 'submitted' : a.status !== 'submitted' && a.level === filter))
    .filter((a) => (a.title + ' ' + courseName(a.courseId)).toLowerCase().includes(query.toLowerCase()))
    .sort((a, b) => (a.status === 'submitted') - (b.status === 'submitted') || b.risk - a.risk);

  function markSubmitted(id) {
    setItems(items.map((a) => (a.id === id ? { ...a, status: 'submitted' } : a)));
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>Assignments</h2>
        <input className="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by title or course" />
      </div>

      <div className="tabs">
        {FILTERS.map(([key, label]) => (
          <button key={key} className={'tab' + (filter === key ? ' tab-active' : '')} onClick={() => setFilter(key)}>{label}</button>
        ))}
      </div>

      <div className="card table-wrap">
        {visible.length === 0 ? (
          <Empty title="No assignments found" hint="Try another filter or search term." />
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
                    <td><RiskBadge level={a.level} risk={a.risk} /></td>
                    <td><div className="actions-inner">
                      <button className="btn btn-outline" onClick={() => setOpenId(openId === a.id ? null : a.id)}>{openId === a.id ? 'Hide' : 'Why?'}</button>
                      {a.status !== 'submitted' && <button className="btn btn-outline" onClick={() => markSubmitted(a.id)}>Mark submitted</button>}
                    </div></td>
                  </tr>
                  {openId === a.id && (
                    <tr className="reason-row">
                      <td colSpan={6}>
                        <strong>Why is it {a.level} risk?</strong>
                        {a.reasons.length === 0 ? (
                          <p className="muted small">No risk factors for this assignment.</p>
                        ) : (
                          <ul>{a.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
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
