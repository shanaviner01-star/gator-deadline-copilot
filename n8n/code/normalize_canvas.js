// n8n Code node: "Normalize Canvas data"
// Input: Canvas assignment groups + assignments (merged), plus the course list
// from the "Canvas: active courses" node. Output: one clean item per open assignment,
// in the same shape the "Demo semester" node produces.
const courses = {};
for (const c of $('Canvas: active courses').all()) {
  courses[c.json.id] = { code: c.json.course_code || '', name: c.json.name || '' };
}

const groups = {};
const assignments = [];
for (const { json } of $input.all()) {
  if ('group_weight' in json && Array.isArray(json.assignments)) {
    const total = json.assignments.reduce((s, a) => s + (a.points_possible || 0), 0);
    groups[json.id] = { name: json.name, weight: json.group_weight || null, total: total || null };
  } else if ('assignment_group_id' in json) {
    assignments.push(json);
  }
}

return assignments
  .filter((a) => a.due_at)
  .map((a) => {
    const g = groups[a.assignment_group_id] || { name: 'Assignments', weight: null, total: null };
    const c = courses[a.course_id] || { code: '', name: '' };
    const state = (a.submission || {}).workflow_state;
    return {
      json: {
        id: String(a.id),
        course_code: c.code,
        course_name: c.name,
        name: a.name,
        due_at: a.due_at,
        points_possible: a.points_possible || 0,
        group_name: g.name,
        group_weight: g.weight,
        group_points_total: g.total,
        submitted: state === 'submitted' || state === 'graded',
        html_url: a.html_url || '',
      },
    };
  });
