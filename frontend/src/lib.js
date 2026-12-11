export function daysLeft(iso) {
  const ms = new Date(iso).getTime() - Date.now();
  return Math.ceil(ms / 86400000);
}

export function formatDue(iso) {
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
}

export function dueText(a) {
  if (a.status === 'submitted') return 'Submitted';
  const d = daysLeft(a.due);
  if (d < 0) return 'Overdue by ' + Math.abs(d) + (Math.abs(d) === 1 ? ' day' : ' days');
  if (d === 0) return 'Due today';
  return 'Due in ' + d + (d === 1 ? ' day' : ' days');
}
