
// Backend parts that are not merged yet can still run on mock data.
// Set a flag to false when the endpoint exists on the backend.
export const USE_MOCK_RISK = false;      // GET /api/assignments/{id}/risk
export const USE_MOCK_SCHEDULE = false;  // POST /api/schedule/generate, GET /api/schedule

const wait = (ms = 300) => new Promise((r) => setTimeout(r, ms));
export const COURSE_COLORS = ['#0d9488', '#6366f1', '#f59e0b', '#ec4899', '#0ea5e9', '#84cc16'];

/* ---------- session ---------- */
export function getToken() {
  try { return localStorage.getItem('ss_token'); } catch { return null; }
}
export function saveUser(user) {
  try { localStorage.setItem('ss_user', JSON.stringify(user)); } catch { /* storage blocked */ }
}
export function loadUser() {
  try {
    if (!localStorage.getItem('ss_token')) return null;
    return JSON.parse(localStorage.getItem('ss_user'));
  } catch { return null; }
}
export function clearSession() {
  try {
    localStorage.removeItem('ss_token');
    localStorage.removeItem('ss_user');
  } catch { /* storage blocked */ }
}

/* ---------- http ---------- */
function errorText(status, data) {
  if (status === 503) return 'The service is temporarily unavailable. Please try again in a moment.';
  const d = data && data.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d) && d.length) {
    return d.map((x) => (x.loc ? String(x.loc[x.loc.length - 1]) + ': ' : '') + x.msg).join('; ');
  }
  return 'Request failed (' + status + ')';
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const token = getToken();
  let res;
  try {
    res = await fetch('/api' + path, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(auth && token ? { Authorization: 'Bearer ' + token } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Cannot reach the server. Check that the backend is running.');
  }
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) {
    if (res.status === 401 && auth) window.dispatchEvent(new Event('ss-unauthorized'));
    const err = new Error(errorText(res.status, data));
    err.status = res.status;
    throw err;
  }
  return data;
}

/* ---------- auth and profile ---------- */
export async function login(email, password) {
  const t = await request('/auth/login', { method: 'POST', body: { email, password }, auth: false });
  try { localStorage.setItem('ss_token', t.access_token); } catch { /* storage blocked */ }
  const user = await request('/me');
  saveUser(user);
  return user;
}

export async function register(name, email, password) {
  await request('/auth/register', { method: 'POST', body: { name, email, password }, auth: false });
  return login(email, password);
}

export async function updateProfile({ name, program }) {
  const user = await request('/me', { method: 'PUT', body: { name, program: program || null } });
  saveUser(user);
  return user;
}

/* ---------- courses ---------- */
function toCourse(c, i) {
  return {
    id: c.id,
    name: c.name,
    code: c.code || '',
    startDate: c.start_date || '',
    endDate: c.end_date || '',
    color: COURSE_COLORS[(c.id ?? i) % COURSE_COLORS.length],
  };
}

export async function getCourses() {
  const list = await request('/courses');
  return list.map(toCourse);
}
const courseBody = (c) => ({
  name: c.name,
  code: c.code || null,
  start_date: c.startDate || null,
  end_date: c.endDate || null,
});
export const createCourse = (c) => request('/courses', { method: 'POST', body: courseBody(c) });
export const updateCourse = (id, c) => request('/courses/' + id, { method: 'PUT', body: courseBody(c) });
export const deleteCourse = (id) => request('/courses/' + id, { method: 'DELETE' });

/* ---------- assignments and risk ---------- */
function utc(s) {
  if (!s) return s;
  return /[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : s + 'Z';
}

function toAssignment(a) {
  return {
    id: a.id,
    courseId: a.course_id,
    title: a.title,
    due: utc(a.due_at),
    weight: a.weight,
    estimatedHours: a.estimated_hours,
    status: a.status,
    score: a.score,
    risk: null,
    level: null,
    reasons: [],
    riskError: '',
  };
}

function mockRisk(a) {
  const left = Math.max((new Date(a.due).getTime() - Date.now()) / 86400000, 0);
  const risk = Math.min(0.95, Math.max(0.05, a.weight / 100 + (left < 3 ? 0.35 : left < 7 ? 0.15 : 0)));
  const level = risk >= 0.6 ? 'high' : risk >= 0.3 ? 'medium' : 'low';
  const reasons = [];
  if (left < 3) reasons.push('Deadline is very close');
  if (a.weight >= 20) reasons.push('High weight assignment');
  if (!reasons.length) reasons.push('No risk factors found');
  return { risk, level, reasons };
}

export async function getRisk(a) {
  if (USE_MOCK_RISK) { await wait(100); return mockRisk(a); }
  const r = await request('/assignments/' + a.id + '/risk');
  return { risk: r.risk, level: r.level, reasons: r.reasons || [] };
}

export async function getAssignments() {
  const list = await request('/assignments');
  return list.map(toAssignment);
}

// assignments with their risk; a failed prediction only affects that row
export async function getAssignmentsWithRisk() {
  const items = await getAssignments();
  return Promise.all(items.map(async (a) => {
    if (a.status === 'submitted') return a;
    try {
      return { ...a, ...(await getRisk(a)) };
    } catch (err) {
      return { ...a, riskError: err.message };
    }
  }));
}

const assignmentBody = (a) => ({
  course_id: Number(a.courseId),
  title: a.title,
  due_at: a.due,
  weight: Number(a.weight),
  estimated_hours: a.estimatedHours ? Number(a.estimatedHours) : null,
});
export const createAssignment = (a) => request('/assignments', { method: 'POST', body: assignmentBody(a) });
export const deleteAssignment = (id) => request('/assignments/' + id, { method: 'DELETE' });
export const submitAssignment = (id) => request('/assignments/' + id + '/submit', { method: 'POST', body: {} });

/* ---------- study sessions ---------- */
export const createStudySession = (s) => request('/study-sessions', {
  method: 'POST',
  body: { course_id: Number(s.courseId), studied_on: s.date, minutes: Number(s.minutes), notes: s.notes ? s.notes : null },
});

/* ---------- analytics ---------- */
export const getSummary = () => request('/analytics/summary');

/* ---------- schedule ---------- */
function mockPlan(assignments, dailyMinutes) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const used = {};
  const blocks = [];
  const warnings = [];
  const pending = assignments.filter((a) => a.status !== 'submitted').sort((a, b) => new Date(a.due) - new Date(b.due));
  pending.forEach((a) => {
    let need = Math.ceil(((a.estimatedHours || 2 + a.weight * 0.1) * 60) / 15) * 15;
    const span = Math.max(1, Math.min(14, Math.floor((new Date(a.due) - today) / 86400000)));
    const per = Math.ceil(need / span / 15) * 15;
    for (let d = 0; d < span && need > 0; d++) {
      const dt = new Date(today.getFullYear(), today.getMonth(), today.getDate() + d);
      const day = dt.getFullYear() + '-' + String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0');
      const free = dailyMinutes - (used[day] || 0);
      const m = Math.min(per, need, free);
      if (m > 0) {
        blocks.push({ assignment_id: a.id, planned_date: day, minutes: m, title: a.title, course_name: a.courseName || '' });
        used[day] = (used[day] || 0) + m;
        need -= m;
      }
    }
    if (need > 0) warnings.push('"' + a.title + '": ' + need + ' minutes do not fit before the deadline');
  });
  return { blocks, warnings };
}

export async function getSchedule() {
  if (USE_MOCK_SCHEDULE) return { blocks: [], warnings: [], mock: true };
  const r = await request('/schedule');
  return Array.isArray(r) ? { blocks: r, warnings: [] } : { blocks: r.blocks || [], warnings: r.warnings || [] };
}

export async function generateSchedule(dailyMinutes, assignments) {
  if (USE_MOCK_SCHEDULE) { await wait(); return { ...mockPlan(assignments, dailyMinutes), mock: true }; }
  const r = await request('/schedule/generate', { method: 'POST', body: { daily_minutes: dailyMinutes } });
  return Array.isArray(r) ? { blocks: r, warnings: [] } : { blocks: r.blocks || [], warnings: r.warnings || [] };
}
