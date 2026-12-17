// n8n Code node: "Demo semester"
// Generates a realistic UF Information Systems course load with due dates
// relative to right now, so the workflow runs without any Canvas login.
const COURSES = {
  'ISM 4212': ['Database Management', { Exams: 50, Projects: 30, Homework: 20 }],
  'ISM 4113': ['Systems Analysis & Design', { Exams: 40, 'Team Project': 40, Quizzes: 20 }],
  'ISM 4220': ['Business Data Communications', { Exams: 45, Labs: 35, Discussions: 20 }],
  'ENT 3003': ['Principles of Entrepreneurship', { Pitch: 35, 'Case Studies': 40, Participation: 25 }],
};
// [course, name, group, points, daysFromNow, hour, groupPointsTotal, submitted]
const ITEMS = [
  ['ISM 4212', 'SQL Homework 6: Joins & Subqueries', 'Homework', 20, 0, 23, 200, false],
  ['ISM 4113', 'Quiz 8: UML Sequence Diagrams', 'Quizzes', 10, 1, 9, 120, false],
  ['ISM 4220', 'Lab 5: Subnetting & Packet Tracer', 'Labs', 50, 1, 23, 350, false],
  ['ENT 3003', 'Case Study: Warby Parker Go-to-Market', 'Case Studies', 100, 2, 23, 400, false],
  ['ISM 4212', 'Exam 2: Normalization & Indexing', 'Exams', 100, 4, 18, 300, false],
  ['ISM 4220', 'Discussion 9: Zero Trust Networks', 'Discussions', 10, 3, 23, 140, false],
  ['ISM 4113', 'Team Project Milestone 3: System Design Doc', 'Team Project', 150, 6, 23, 500, false],
  ['ENT 3003', 'Pitch Deck Draft', 'Pitch', 50, 8, 23, 200, false],
  ['ISM 4212', 'Project Phase 2: ER Diagram + Schema', 'Projects', 75, 9, 23, 300, false],
  ['ISM 4220', 'Exam 2', 'Exams', 100, 11, 18, 200, false],
  ['ISM 4113', 'Quiz 9: Use Case Modeling', 'Quizzes', 10, 8, 9, 120, false],
  ['ENT 3003', 'Weekly Reflection 11', 'Participation', 5, 5, 23, 75, false],
  ['ISM 4212', 'SQL Homework 5: Aggregates', 'Homework', 20, -1, 23, 200, true],
  ['ISM 4220', 'Lab 6: Wireshark Traffic Analysis', 'Labs', 50, 13, 23, 350, false],
];

const now = new Date();
return ITEMS.map(([code, name, group, pts, days, hour, total, submitted], i) => {
  const due = new Date(now);
  due.setDate(due.getDate() + days);
  due.setHours(hour, hour === 23 ? 59 : 0, 0, 0);
  const [courseName, weights] = COURSES[code];
  return {
    json: {
      id: `demo-${i + 1}`,
      course_code: code,
      course_name: courseName,
      name,
      due_at: due.toISOString(),
      points_possible: pts,
      group_name: group,
      group_weight: weights[group] ?? null,
      group_points_total: total,
      submitted,
      html_url: `https://ufl.instructure.com/courses/demo/assignments/${i + 1}`,
    },
  };
});
