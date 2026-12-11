const day = (n) => {
  const d = new Date();
  d.setDate(d.getDate() + n);
  d.setHours(23, 59, 0, 0);
  return d.toISOString();
};

export const mockUser = {
  id: 1,
  name: 'Demo Student',
  email: 'demo@smartstudy.app',
  program: 'Software Engineering',
};

export const mockCourses = [
  { id: 1, name: 'Database Systems', code: 'CS301', color: '#0d9488', progress: 72, credits: 3 },
  { id: 2, name: 'Software Engineering', code: 'CS305', color: '#6366f1', progress: 55, credits: 3 },
  { id: 3, name: 'Big Data Analytics', code: 'CS410', color: '#f59e0b', progress: 38, credits: 2 },
  { id: 4, name: 'Academic English', code: 'EN201', color: '#ec4899', progress: 85, credits: 2 },
];

export const mockAssignments = [
  { id: 1, courseId: 1, title: 'ER diagram and schema', due: day(2), weight: 20, status: 'pending', risk: 0.71, level: 'high', reasons: ['Few active study days recently', 'High weight assignment'] },
  { id: 2, courseId: 2, title: 'Individual report', due: day(5), weight: 15, status: 'pending', risk: 0.46, level: 'medium', reasons: ['Past work was often submitted close to the deadline'] },
  { id: 3, courseId: 3, title: 'Spark lab 2', due: day(8), weight: 10, status: 'pending', risk: 0.22, level: 'low', reasons: ['Regular study activity'] },
  { id: 4, courseId: 4, title: 'Research proposal', due: day(11), weight: 25, status: 'pending', risk: 0.35, level: 'medium', reasons: ['No history for this course type'] },
  { id: 5, courseId: 1, title: 'SQL quiz', due: day(-3), weight: 5, status: 'submitted', risk: 0.1, level: 'low', reasons: [] },
];

export const mockWeeklyHours = [2, 3.5, 1.5, 4, 5.5, 2, 1];

// day: 0 = Monday ... 6 = Sunday
export const mockBlocks = [
  { id: 1, courseId: 1, day: 0, start: '18:00', hours: 2 },
  { id: 2, courseId: 2, day: 1, start: '10:00', hours: 1 },
  { id: 3, courseId: 3, day: 2, start: '19:00', hours: 2 },
  { id: 4, courseId: 1, day: 3, start: '18:00', hours: 1 },
  { id: 5, courseId: 4, day: 5, start: '14:00', hours: 2 },
];

export const mockWeeklyTotals = [8, 11, 9, 14, 12, 19.5];
