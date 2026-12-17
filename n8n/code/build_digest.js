// n8n Code node: "Build digest email"
// Turns the plan into an email-safe HTML digest. If the AI coach node ran,
// its note replaces the rule-based one.
const data = $('Score & plan').first().json;
const ai = $input.first().json;
const aiNote = ai?.choices?.[0]?.message?.content?.trim();
const note = aiNote || data.coach_note;

const ORANGE = '#FA4616', BLUE = '#0021A5';
const RISK = { high: '#C62828', medium: '#E08A00', low: '#2E7D32' };
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (iso) => new Date(iso).toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });

const row = (a) => `<tr>
  <td style="padding:8px;border-bottom:1px solid #eee;font-weight:bold;color:${BLUE}">${Math.round(a.priority)}</td>
  <td style="padding:8px;border-bottom:1px solid #eee"><b>${esc(a.name)}</b><br>
    <span style="color:#666;font-size:12px">${esc(a.course_code)} · ${esc(a.reasons.join('; '))}</span></td>
  <td style="padding:8px;border-bottom:1px solid #eee;white-space:nowrap">${fmt(a.due_at)}</td>
  <td style="padding:8px;border-bottom:1px solid #eee;color:${RISK[a.risk]};font-weight:bold">${a.risk.toUpperCase()}</td></tr>`;

const sections = ['Overdue', 'Today', 'This week', 'Later'].map((tier) => {
  const items = data.assignments.filter((a) => a.tier === tier);
  if (!items.length) return '';
  return `<h3 style="color:${ORANGE};margin:20px 0 6px">${tier} (${items.length})</h3>
    <table width="100%" cellspacing="0" style="border-collapse:collapse;font-size:14px">${items.map(row).join('')}</table>`;
}).join('');

const todayKey = data.plan.workload[0]?.date;
const todayBlocks = data.plan.blocks.filter((b) => b.date === todayKey);
const todayList = todayBlocks.length
  ? todayBlocks.map((b) => `<li>${b.hours}h · ${esc(b.course_code)}: ${esc(b.assignment_name)}</li>`).join('')
  : '<li>No study blocks scheduled today.</li>';
const week = data.plan.workload.slice(0, 7).map((d) =>
  `<td style="text-align:center;font-size:12px;padding:6px;background:${d.planned_hours >= d.capacity ? '#FFE3D9' : '#EEF1FB'}">${d.weekday}<br><b>${d.planned_hours}h</b></td>`).join('');
const conflicts = data.plan.conflicts.map((c) =>
  `<li>${esc(c.assignment_name)} (${esc(c.course_code)}): ${c.unscheduled_hours}h won't fit before it's due</li>`).join('');

const html = `<div style="background:#f4f5f7;padding:24px;font-family:Arial,Helvetica,sans-serif;color:#222">
<div style="max-width:640px;margin:auto;background:#fff;border-radius:10px;overflow:hidden">
<div style="background:${BLUE};color:#fff;padding:20px 24px">
  <div style="font-size:12px;letter-spacing:1px;color:${ORANGE};font-weight:bold">GATOR DEADLINE COPILOT</div>
  <div style="font-size:22px;font-weight:bold;margin-top:4px">Your plan for ${new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</div>
  <div style="font-size:13px;opacity:.85;margin-top:4px">${data.summary.open_assignments} open assignments · ${data.summary.planned_hours}h planned over 2 weeks</div>
</div>
<div style="padding:20px 24px">
  <div style="background:#FFF4EF;border-left:4px solid ${ORANGE};padding:12px 14px;font-size:14px;line-height:1.5"><b>Coach:</b> ${esc(note)}</div>
  <h3 style="color:${ORANGE};margin:20px 0 6px">Today's study blocks</h3><ul style="font-size:14px">${todayList}</ul>
  ${sections}
  <h3 style="color:${ORANGE};margin:20px 0 6px">This week's workload</h3><table cellspacing="4"><tr>${week}</tr></table>
  ${conflicts ? `<h3 style="color:#C62828;margin:20px 0 6px">Conflicts</h3><ul style="font-size:14px">${conflicts}</ul>` : ''}
</div></div></div>`;

const top = data.assignments[0];
return [{
  json: {
    subject: `🐊 ${data.summary.due_today} due soon · start with ${top ? top.name : 'nothing urgent'}`,
    html,
    coach_note: note,
    coach_source: aiNote ? 'llm' : 'rules',
  },
}];
