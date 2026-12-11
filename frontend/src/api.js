import { mockUser, mockCourses, mockAssignments, mockBlocks, mockWeeklyTotals } from './mock.js';

export const USE_MOCK = true;

const wait = (ms = 400) => new Promise((r) => setTimeout(r, ms));

export function getToken() {
  try { return localStorage.getItem('ss_token'); } catch { return null; }
}

export function saveSession(token, user) {
  try {
    localStorage.setItem('ss_token', token);
    localStorage.setItem('ss_user', JSON.stringify(user));
  } catch { /* storage blocked */ }
}

export function clearSession() {
  try {
    localStorage.removeItem('ss_token');
    localStorage.removeItem('ss_user');
  } catch { /* storage blocked */ }
}

export function loadUser() {
  try { return JSON.parse(localStorage.getItem('ss_user')); } catch { return null; }
}

async function request(path, options = {}) {
  const token = getToken();
  const res = await fetch('/api' + path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: 'Bearer ' + token } : {}),
    },
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) {
    let message = 'Request failed (' + res.status + ')';
    try {
      const data = await res.json();
      if (data.detail) message = typeof data.detail === 'string' ? data.detail : message;
    } catch { /* no json body */ }
    throw new Error(message);
  }
  return res.status === 204 ? null : res.json();
}

export async function login(email, password) {
  if (USE_MOCK) {
    await wait();
    if (password === 'wrongpass') throw new Error('Incorrect email or password');
    return { token: 'mock-token', user: { ...mockUser, email } };
  }
  return request('/auth/login', { method: 'POST', body: { email, password } });
}

export async function register(name, email, password) {
  if (USE_MOCK) {
    await wait();
    return { token: 'mock-token', user: { ...mockUser, name, email } };
  }
  return request('/auth/register', { method: 'POST', body: { name, email, password } });
}

export async function getCourses() {
  if (USE_MOCK) { await wait(); return mockCourses; }
  return request('/courses');
}

export async function getAssignments() {
  if (USE_MOCK) { await wait(); return mockAssignments; }
  return request('/assignments');
}

export async function getSchedule() {
  if (USE_MOCK) { await wait(); return mockBlocks; }
  return request('/schedule');
}

export async function getWeeklyTotals() {
  if (USE_MOCK) { await wait(); return mockWeeklyTotals; }
  return request('/analytics/weekly-hours');
}

export async function updateProfile(profile) {
  if (USE_MOCK) { await wait(); return profile; }
  return request('/profile', { method: 'PUT', body: profile });
}

export async function changePassword(current, next) {
  if (USE_MOCK) {
    await wait();
    if (current === 'wrongpass') throw new Error('Current password is incorrect');
    return null;
  }
  return request('/profile/password', { method: 'POST', body: { current, next } });
}
