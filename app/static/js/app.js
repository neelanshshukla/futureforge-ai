/* Futureforge AI frontend: vanilla JS, no build step. */
const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const showError = (el, err) => { el.innerHTML = `<p class="error">${esc(err.message)}</p>`; };

async function api(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

/* ---------- Tabs ---------- */
document.querySelectorAll(".sidebar button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".sidebar button").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === btn.dataset.tab));
    const tab = btn.dataset.tab;
    if (tab === "dashboard") loadDashboard();
    if (tab === "students") loadStudents();
    if (tab === "performance") loadStudentOptions();
  });
});

/* ---------- Dashboard ---------- */
async function loadDashboard() {
  const stats = $("#stats");
  try {
    const s = await api("/dashboard");
    const cards = [
      ["Students", s.total_students],
      ["Avg attendance %", s.avg_attendance],
      ["Avg score %", s.avg_score],
      ["High-risk students", s.high_risk_students],
    ];
    stats.innerHTML = cards
      .map(([label, value]) => `<div class="card stat"><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`)
      .join("");
  } catch (err) {
    showError(stats, err);
  }
}

async function loadHealth() {
  try {
    const h = await api("/health");
    $("#mode-badge").textContent = h.llm_enabled ? `AI mode: ${h.provider}` : "Rule-based mode";
  } catch {
    $("#mode-badge").textContent = "offline";
  }
}

/* ---------- Students ---------- */
const NUMERIC_FIELDS = ["semester", "attendance", "avg_score", "study_hours", "on_time_submissions"];

$("#student-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("#student-msg");
  const body = {};
  for (const el of e.target.elements) {
    if (!el.name) continue;
    const value = el.value.trim();
    if (value === "") continue;
    body[el.name] = NUMERIC_FIELDS.includes(el.name) ? Number(value) : value;
  }
  try {
    await api("/students", { method: "POST", body: JSON.stringify(body) });
    e.target.reset();
    msg.textContent = "Student saved.";
    loadStudents();
    loadDashboard();
  } catch (err) {
    msg.textContent = err.message;
  }
});

async function loadStudents() {
  const msg = $("#student-msg");
  try {
    const rows = await api("/students");
    $("#students-table tbody").innerHTML = rows.length
      ? rows.map((r) => `
          <tr>
            <td>${esc(r.name)}</td><td>${esc(r.email)}</td><td>${esc(r.program)}</td>
            <td>${esc(r.attendance)}</td><td>${esc(r.avg_score)}</td>
            <td>
              <button class="secondary" data-action="insights" data-id="${esc(r.id)}">Insights</button>
              <button class="danger" data-action="delete" data-id="${esc(r.id)}">Delete</button>
            </td>
          </tr>`).join("")
      : `<tr><td colspan="6">No students yet. Add one above.</td></tr>`;
  } catch (err) {
    msg.textContent = err.message;
  }
}

$("#students-table").addEventListener("click", async (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  const id = btn.dataset.id;
  if (btn.dataset.action === "delete") {
    if (!confirm("Delete this student?")) return;
    await api(`/students/${id}`, { method: "DELETE" });
    loadStudents();
    loadDashboard();
  } else {
    showInsights(id, $("#student-insights"));
  }
});

async function showInsights(id, target) {
  target.innerHTML = "<p class='hint'>Analyzing…</p>";
  try {
    const r = await api(`/students/${id}/insights`);
    const p = r.performance;
    target.innerHTML = `
      <div class="card">
        <h3>${esc(r.student.name)}: ${esc(p.risk_level)} risk</h3>
        <p class="score">${Math.round(p.at_risk_probability * 100)}% at-risk probability</p>
        <p><b>Main risk factors:</b> ${esc(p.risk_factors.join(", ") || "none")}</p>
        <ul>${p.suggestions.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
        <h4>Recommended careers</h4>
        ${r.career_recommendations.map((c) => `<p><b>${esc(c.title)}</b> (${c.match_score}%)</p>`).join("")}
      </div>`;
  } catch (err) {
    showError(target, err);
  }
}

/* ---------- Performance ---------- */
async function loadStudentOptions() {
  const select = $("#perf-select");
  try {
    const rows = await api("/students");
    select.innerHTML = rows.length
      ? rows.map((r) => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join("")
      : `<option value="">No students yet</option>`;
  } catch (err) {
    showError($("#perf-result"), err);
  }
}

$("#perf-btn").addEventListener("click", () => {
  const id = $("#perf-select").value;
  if (!id) return;
  showInsights(id, $("#perf-result"));
});

/* ---------- Admissions ---------- */
$("#admission-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("#admission-result");
  try {
    const r = await api("/admissions/ask", {
      method: "POST",
      body: JSON.stringify({ question: e.target.question.value }),
    });
    const source = r.matched_question ? `Matched FAQ: ${esc(r.matched_question)}` : "No FAQ match";
    const mode = r.generated_by === "llm" ? "AI-generated" : "FAQ-based";
    out.innerHTML = `<div class="card"><p>${esc(r.answer)}</p><p class="hint">${source} · ${mode}</p></div>`;
  } catch (err) {
    showError(out, err);
  }
});

/* ---------- Career ---------- */
$("#career-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("#career-result");
  out.innerHTML = "<p class='hint'>Matching careers…</p>";
  try {
    const r = await api("/career/recommend", {
      method: "POST",
      body: JSON.stringify({ skills: e.target.skills.value, interests: e.target.interests.value }),
    });
    out.innerHTML = r.recommendations.map((c) => `
      <div class="card">
        <h3>${esc(c.title)} <span class="badge">${c.match_score}% match</span></h3>
        <p>${esc(c.description)}</p>
        <p><b>You have:</b> ${esc(c.matched_skills.join(", ") || "none yet")}</p>
        <p><b>To learn:</b> ${esc(c.missing_skills.join(", ") || "nothing, you're ready")}</p>
        <p class="hint">Suggested courses: ${esc(c.suggested_courses.join(" · "))}</p>
      </div>`).join("");
  } catch (err) {
    showError(out, err);
  }
});

/* ---------- Resume ---------- */
$("#resume-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("#resume-result");
  out.innerHTML = "<p class='hint'>Analyzing resume…</p>";
  try {
    const res = await fetch("/api/resume/analyze", { method: "POST", body: new FormData(e.target) });
    const r = await res.json();
    if (!res.ok) throw new Error(r.error || "Analysis failed");
    const yes = (flag) => (flag ? "✔" : "✘");
    out.innerHTML = `
      <div class="card">
        <p class="score">Resume score: ${r.score}/100</p>
        <p><b>Contact:</b> email ${yes(r.contact.email)} · phone ${yes(r.contact.phone)} · LinkedIn ${yes(r.contact.linkedin)}</p>
        <p><b>Sections:</b> ${Object.entries(r.sections).map(([k, v]) => `${esc(k)} ${yes(v)}`).join(" · ")}</p>
        <p><b>Action verbs:</b> ${r.action_verbs_found} · <b>Quantified achievements:</b> ${r.quantified_achievements}</p>
        <p><b>Skills detected:</b> ${esc(r.skills_detected.join(", ") || "none")}</p>
        ${r.role_fit ? `<p><b>Fit for ${esc(r.role_fit.role)}:</b> ${r.role_fit.match_percent}%</p>` : ""}
        <h4>Suggestions</h4>
        <ul>${r.suggestions.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
        ${r.ai_feedback ? `<h4>AI feedback</h4><p>${esc(r.ai_feedback)}</p>` : ""}
      </div>`;
  } catch (err) {
    showError(out, err);
  }
});

/* ---------- Interview ---------- */
$("#iv-btn").addEventListener("click", async () => {
  const role = encodeURIComponent($("#iv-role").value);
  const kind = $("#iv-type").value;
  const out = $("#iv-questions");
  try {
    const r = await api(`/interview/questions?role=${role}&type=${kind}&count=5`);
    out.innerHTML = r.questions.map((q, i) => `
      <div class="card">
        <p><b>${esc(q.type)}:</b> ${esc(q.question)}</p>
        <textarea data-i="${i}" rows="4" placeholder="Type your answer (aim for 60 to 200 words, STAR format)"></textarea>
        <p><button class="secondary eval" data-i="${i}">Evaluate my answer</button></p>
        <div id="ans-${i}"></div>
      </div>`).join("");
  } catch (err) {
    showError(out, err);
  }
});

$("#iv-questions").addEventListener("click", async (e) => {
  const btn = e.target.closest(".eval");
  if (!btn) return;
  const i = btn.dataset.i;
  const answer = document.querySelector(`#iv-questions textarea[data-i="${i}"]`).value;
  const out = document.getElementById(`ans-${i}`);
  try {
    const r = await api("/interview/evaluate", { method: "POST", body: JSON.stringify({ answer }) });
    out.innerHTML = `<p class="score">${r.score}/100</p><ul>${r.feedback.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>`;
  } catch (err) {
    showError(out, err);
  }
});

/* ---------- Learning path ---------- */
$("#learning-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const out = $("#learning-result");
  out.innerHTML = "<p class='hint'>Building your plan…</p>";
  try {
    const r = await api("/learning-path", {
      method: "POST",
      body: JSON.stringify({
        target_career: f.target_career.value,
        current_skills: f.current_skills.value,
        weeks: Number(f.weeks.value),
        hours_per_week: Number(f.hours_per_week.value),
      }),
    });
    out.innerHTML = `
      <p class="hint">${r.weeks} weeks · ${r.total_hours} total hours for ${esc(r.target_career)}</p>
      ${r.phases.map((p) => `
        <div class="card">
          <h3>Weeks ${p.start_week}–${p.end_week}: ${esc(p.focus)}</h3>
          <p class="hint">≈ ${p.estimated_hours} hours</p>
          <ul>${p.tasks.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
        </div>`).join("")}`;
  } catch (err) {
    showError(out, err);
  }
});

/* ---------- Boot ---------- */
loadHealth();
loadDashboard();
