// n8n Code node: "Score & plan"
// Same algorithm as copilot/priority.py + copilot/planner.py in the repo:
//   priority = 50% urgency + 35% grade impact + 15% workload pressure
// then earliest-deadline-first study planning, load-balanced in 30-minute slices.
const EFFORT_RULES = [
  [/\bexam|midterm|final\b/, 6], [/project|milestone|design doc|phase/, 7],
  [/pitch|deck|presentation/, 5], [/case study|paper|essay|report/, 4.5],
  [/\blab\b/, 3], [/homework|\bhw\b|problem set/, 2.5], [/quiz/, 1],
  [/discussion|reflection|participation/, 0.75],
];
const W = { urgency: 0.5, impact: 0.35, pressure: 0.15 };
const HALF_LIFE_H = 72, IMPACT_CAP = 15, HORIZON = 14;
const WEEKDAY_CAP = 4, WEEKEND_CAP = 5, MAX_PER_ITEM_DAY = 2.5, SLICE = 0.5;

const now = new Date();
const dayKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const r1 = (x) => Math.round(x * 10) / 10;

function effort(a) {
  const text = `${a.name} ${a.group_name}`.toLowerCase();
  for (const [re, h] of EFFORT_RULES) if (re.test(text)) return h;
  return 2;
}

// ---------- 1. Score ----------
const ranked = $input.all().map((i) => i.json).filter((a) => !a.submitted).map((a) => {
  const due = new Date(a.due_at);
  const est = effort(a);
  const share = a.group_weight && a.group_points_total
    ? (a.group_weight * a.points_possible) / a.group_points_total
    : Math.min(a.points_possible / 10, IMPACT_CAP);
  const hoursLeft = (due - now) / 36e5;
  const urgency = hoursLeft <= 0 ? 1 : Math.exp((-Math.LN2 * hoursLeft) / HALF_LIFE_H);
  const impact = Math.min(share / IMPACT_CAP, 1);
  const pressure = Math.min(est / ((Math.max(hoursLeft, 1) / 24) * 4), 1);
  const priority = r1(100 * (W.urgency * urgency + W.impact * impact + W.pressure * pressure));

  const tier = hoursLeft <= 0 ? 'Overdue'
    : hoursLeft <= 24 || priority >= 70 ? 'Today'
    : hoursLeft <= 168 ? 'This week' : 'Later';
  const risk = hoursLeft <= 0 || pressure >= 0.8 ? 'high' : pressure >= 0.45 ? 'medium' : 'low';

  const reasons = [hoursLeft <= 0 ? 'past due'
    : hoursLeft < 24 ? `due in ${Math.round(hoursLeft)}h` : `due in ${(hoursLeft / 24).toFixed(1)} days`];
  if (share >= 5) reasons.push(`worth ${share.toFixed(1)}% of your ${a.course_code} grade`);
  reasons.push(`~${est}h of work`);
  if (risk === 'high' && hoursLeft > 0) reasons.push('tight on time, start now');

  return { ...a, est_hours: est, grade_share: Math.round(share * 100) / 100, hours_left: r1(hoursLeft),
           urgency: Math.round(urgency * 1000) / 1000, priority, tier, risk, reasons };
}).sort((x, y) => y.priority - x.priority || new Date(x.due_at) - new Date(y.due_at));

// ---------- 2. Plan ----------
const days = [...Array(HORIZON)].map((_, i) => { const d = new Date(now); d.setDate(d.getDate() + i); return d; });
const cap = {};
for (const d of days) cap[dayKey(d)] = [0, 6].includes(d.getDay()) ? WEEKEND_CAP : WEEKDAY_CAP;
const todayKey = dayKey(now);
cap[todayKey] = Math.min(cap[todayKey], Math.max(0, 23 - now.getHours() - now.getMinutes() / 60));
const capacity0 = { ...cap };

const blocks = [], conflicts = [];
const queue = ranked.filter((a) => a.hours_left > 0)
  .sort((x, y) => new Date(x.due_at) - new Date(y.due_at) || y.priority - x.priority);
for (const a of queue) {
  const due = new Date(a.due_at);
  const lastKey = dayKey(due);
  const usable = days.map(dayKey).filter((k) => k < lastKey || (k === lastKey && due.getHours() >= 18));
  const perDay = {};
  let need = a.est_hours;
  while (need > 0.01) {
    const open = usable.filter((k) => cap[k] >= SLICE && (perDay[k] || 0) + SLICE <= MAX_PER_ITEM_DAY);
    if (!open.length) break;
    const k = open.reduce((best, x) => (cap[x] > cap[best] ? x : best)); // most free time, earliest on ties
    cap[k] -= SLICE; perDay[k] = (perDay[k] || 0) + SLICE; need -= SLICE;
  }
  for (const k of Object.keys(perDay).sort()) {
    blocks.push({ date: k, assignment_id: a.id, course_code: a.course_code, assignment_name: a.name, hours: perDay[k] });
  }
  if (need > 0.01) {
    conflicts.push({ assignment_id: a.id, assignment_name: a.name, course_code: a.course_code,
                     unscheduled_hours: r1(need), due_at: a.due_at });
  }
}

const workload = days.map((d) => {
  const k = dayKey(d);
  return { date: k, weekday: d.toLocaleDateString('en-US', { weekday: 'short' }),
           planned_hours: r1(blocks.filter((b) => b.date === k).reduce((s, b) => s + b.hours, 0)),
           capacity: [0, 6].includes(d.getDay()) ? WEEKEND_CAP : WEEKDAY_CAP };
});

// ---------- 3. Rule-based coach note (replaced by the AI note when that node is on) ----------
let note = 'Nothing due in the next two weeks. Great time to get ahead on a project.';
if (ranked.length) {
  const t = ranked[0];
  const parts = [`Start with ${t.name} for ${t.course_code}: ${t.reasons.join(', ')}.`];
  const heavy = workload.reduce((m, d) => (d.planned_hours > m.planned_hours ? d : m), workload[0]);
  if (heavy.planned_hours >= heavy.capacity) parts.push(`${heavy.weekday} is your heaviest day (${heavy.planned_hours}h planned), so front-load work before it.`);
  parts.push(conflicts.length
    ? `Heads up: ${conflicts[0].assignment_name} still needs about ${conflicts[0].unscheduled_hours}h that doesn't fit your schedule. Consider starting it early or asking for help.`
    : 'Everything fits your schedule if you follow the plan.');
  note = parts.join(' ');
}

return [{
  json: {
    generated_at: now.toISOString(),
    coach_note: note,
    coach_source: 'rules',
    summary: {
      open_assignments: ranked.length,
      due_today: ranked.filter((a) => a.tier === 'Today' || a.tier === 'Overdue').length,
      high_risk: ranked.filter((a) => a.risk === 'high').length,
      planned_hours: r1(blocks.reduce((s, b) => s + b.hours, 0)),
      conflicts: conflicts.length,
    },
    assignments: ranked,
    plan: { blocks, workload, conflicts },
  },
}];
