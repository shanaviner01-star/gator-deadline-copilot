"""Builds gator-deadline-copilot.workflow.json from the JS files in n8n/code/.

Keeping the Code-node JavaScript in real .js files makes it readable and testable;
run `python n8n/build_workflow.py` after editing them, then import the JSON into n8n.
"""
import json
import uuid
from pathlib import Path

HERE = Path(__file__).parent
code = lambda f: (HERE / "code" / f).read_text()
nid = lambda: str(uuid.uuid4())


def node(name, type_, version, pos, params, **extra):
    return {"id": nid(), "name": name, "type": f"n8n-nodes-base.{type_}", "typeVersion": version,
            "position": pos, "parameters": params, **extra}


def sticky(name, text, pos, w, h, color):
    return node(name, "stickyNote", 1, pos, {"content": text, "width": w, "height": h, "color": color})


CANVAS_AUTH = {"authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth"}

nodes = [
    sticky("About", "## 🐊 Gator Deadline Copilot\nPulls your UF Canvas assignments, ranks them by **urgency, grade weight and workload**, "
           "builds a load-balanced 2-week study plan, and emails you a daily digest.\n\n"
           "**Quick start:** leave `demo_mode = true` in Settings and click *Test workflow*.\n\n"
           "**Real Canvas:** set `demo_mode = false`, then add a *Header Auth* credential "
           "(`Authorization: Bearer <your Canvas token>`) to the three Canvas nodes.",
           [-60, -380], 420, 300, 4),
    sticky("Canvas branch", "### Live Canvas data\nCourses → assignment groups (for grade weights) + future assignments, "
           "merged and normalized to one clean item per assignment.", [760, 260], 900, 420, 7),
    sticky("AI + delivery", "### AI coach + delivery\nTurn on **AI coach** after adding an OpenAI key "
           "(Header Auth `Authorization: Bearer sk-...`). Turn on **Email me the digest** after connecting Gmail. "
           "Both are off so the demo runs with zero setup.", [1900, -380], 560, 230, 5),

    node("Every weekday 7am", "scheduleTrigger", 1.2, [0, -60],
         {"rule": {"interval": [{"field": "cronExpression", "expression": "0 7 * * 1-5"}]}}),
    node("Test workflow", "manualTrigger", 1, [0, 100], {}),
    node("Dashboard API", "webhook", 2, [0, 260],
         {"httpMethod": "GET", "path": "gator-copilot", "responseMode": "responseNode", "options": {}},
         webhookId=nid()),

    node("Settings", "set", 3.4, [240, 100], {
        "mode": "manual",
        "assignments": {"assignments": [
            {"id": nid(), "name": "demo_mode", "value": True, "type": "boolean"},
            {"id": nid(), "name": "canvas_base_url", "value": "https://ufl.instructure.com", "type": "string"},
            {"id": nid(), "name": "digest_email", "value": "you@ufl.edu", "type": "string"},
        ]},
        "options": {},
    }),
    node("Demo mode?", "if", 2, [480, 100], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
            "conditions": [{"id": nid(), "leftValue": "={{ $json.demo_mode }}", "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and",
        },
        "options": {},
    }),
    node("Demo semester", "code", 2, [800, -40], {"jsCode": code("demo_semester.js")}),

    node("Canvas: active courses", "httpRequest", 4.2, [800, 380], {
        "url": "={{ $json.canvas_base_url }}/api/v1/courses",
        **CANVAS_AUTH,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "enrollment_state", "value": "active"},
                                           {"name": "per_page", "value": "100"}]},
        "options": {},
    }),
    node("Canvas: assignment groups", "httpRequest", 4.2, [1060, 320], {
        "url": "={{ $('Settings').first().json.canvas_base_url }}/api/v1/courses/{{ $json.id }}/assignment_groups",
        **CANVAS_AUTH,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "include[]", "value": "assignments"},
                                           {"name": "per_page", "value": "100"}]},
        "options": {},
    }, onError="continueRegularOutput"),
    node("Canvas: upcoming assignments", "httpRequest", 4.2, [1060, 500], {
        "url": "={{ $('Settings').first().json.canvas_base_url }}/api/v1/courses/{{ $json.id }}/assignments",
        **CANVAS_AUTH,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "bucket", "value": "future"},
                                           {"name": "include[]", "value": "submission"},
                                           {"name": "order_by", "value": "due_at"},
                                           {"name": "per_page", "value": "100"}]},
        "options": {},
    }, onError="continueRegularOutput"),
    node("Merge Canvas data", "merge", 3, [1300, 400], {}),
    node("Normalize Canvas data", "code", 2, [1500, 400], {"jsCode": code("normalize_canvas.js")}),

    node("Score & plan", "code", 2, [1720, 100], {"jsCode": code("score_and_plan.js")}),
    node("Send to dashboard", "respondToWebhook", 1.1, [1980, 280], {
        "respondWith": "json", "responseBody": "={{ $json }}",
        "options": {"responseHeaders": {"entries": [{"name": "Access-Control-Allow-Origin", "value": "*"}]}},
    }),
    node("AI coach", "httpRequest", 4.2, [1980, -60], {
        "method": "POST",
        "url": "https://api.openai.com/v1/chat/completions",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ model: 'gpt-4o-mini', temperature: 0.4, max_tokens: 220, messages: ["
                    "{ role: 'system', content: 'You are a calm, practical study coach for a University of Florida student. "
                    "In 3-4 short sentences: what to start first today and why, one thing to watch this week, and one "
                    "encouraging line. Use only the facts given. No markdown, no emojis.' },"
                    "{ role: 'user', content: JSON.stringify({ top: $json.assignments.slice(0, 6).map(a => ({ course: a.course_code, "
                    "name: a.name, tier: a.tier, risk: a.risk, reasons: a.reasons })), week: $json.plan.workload.slice(0, 7), "
                    "conflicts: $json.plan.conflicts }) }] }) }}",
        "options": {},
    }, disabled=True, onError="continueRegularOutput"),
    node("Build digest email", "code", 2, [2200, -60], {"jsCode": code("build_digest.js")}),
    node("Email me the digest", "gmail", 2.1, [2420, -60], {
        "sendTo": "={{ $('Settings').first().json.digest_email }}",
        "subject": "={{ $json.subject }}",
        "message": "={{ $json.html }}",
        "options": {"appendAttribution": False},
    }, disabled=True),
]

def link(a, b, out=0, inp=0):
    connections.setdefault(a, {"main": []})
    while len(connections[a]["main"]) <= out:
        connections[a]["main"].append([])
    connections[a]["main"][out].append({"node": b, "type": "main", "index": inp})

connections: dict = {}
for trig in ["Every weekday 7am", "Test workflow", "Dashboard API"]:
    link(trig, "Settings")
link("Settings", "Demo mode?")
link("Demo mode?", "Demo semester", out=0)
link("Demo mode?", "Canvas: active courses", out=1)
link("Canvas: active courses", "Canvas: assignment groups")
link("Canvas: active courses", "Canvas: upcoming assignments")
link("Canvas: assignment groups", "Merge Canvas data", inp=0)
link("Canvas: upcoming assignments", "Merge Canvas data", inp=1)
link("Merge Canvas data", "Normalize Canvas data")
link("Demo semester", "Score & plan")
link("Normalize Canvas data", "Score & plan")
link("Score & plan", "AI coach")
link("Score & plan", "Send to dashboard")
link("AI coach", "Build digest email")
link("Build digest email", "Email me the digest")

workflow = {
    "name": "Gator Deadline Copilot",
    "nodes": nodes,
    "connections": connections,
    "settings": {"executionOrder": "v1", "timezone": "America/New_York"},
    "pinData": {},
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}
out = HERE / "gator-deadline-copilot.workflow.json"
out.write_text(json.dumps(workflow, indent=2))
print(f"wrote {out} ({len(nodes)} nodes)")
