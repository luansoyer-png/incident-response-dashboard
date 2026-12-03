/* Incident Response Dashboard - Safe DOM client (no innerHTML injection) */
(function () {
  "use strict";

  let selectedIncidentId = null;

  const kpiTotal = document.getElementById("kpi-total");
  const kpiActive = document.getElementById("kpi-active");
  const kpiCritical = document.getElementById("kpi-critical");
  const kpiHigh = document.getElementById("kpi-high");
  const tbody = document.getElementById("incidents-tbody");
  const resultsCount = document.getElementById("results-count");

  const filterQ = document.getElementById("filter-q");
  const filterCategory = document.getElementById("filter-category");
  const filterSeverity = document.getElementById("filter-severity");
  const filterStatus = document.getElementById("filter-status");
  const incCategory = document.getElementById("inc-category");
  const incOccurred = document.getElementById("inc-occurred");

  const detailTitle = document.getElementById("detail-title");
  const detailCode = document.getElementById("detail-code");
  const detailBody = document.getElementById("detail-body");
  const detailMeta = document.getElementById("detail-meta");
  const detailDescription = document.getElementById("detail-description");
  const detailEvidence = document.getElementById("detail-evidence");
  const timelineList = document.getElementById("timeline-list");
  const newStatusSelect = document.getElementById("new-status");

  async function loadMeta() {
    const res = await fetch("/api/meta");
    const meta = await res.json();
    meta.categories.forEach((cat) => {
      const opt1 = document.createElement("option");
      opt1.value = cat;
      opt1.textContent = cat;
      filterCategory.appendChild(opt1);

      const opt2 = document.createElement("option");
      opt2.value = cat;
      opt2.textContent = cat;
      incCategory.appendChild(opt2);
    });
  }

  async function loadStats() {
    const res = await fetch("/api/stats");
    const stats = await res.json();
    kpiTotal.textContent = String(stats.total);
    kpiActive.textContent = String(stats.open_active);
    kpiCritical.textContent = String(stats.by_severity.CRITICAL || 0);
    kpiHigh.textContent = String(stats.by_severity.HIGH || 0);
  }

  async function loadIncidents() {
    const params = new URLSearchParams();
    if (filterQ.value.trim()) params.set("q", filterQ.value.trim());
    if (filterCategory.value) params.set("category", filterCategory.value);
    if (filterSeverity.value) params.set("severity", filterSeverity.value);
    if (filterStatus.value) params.set("status", filterStatus.value);

    const res = await fetch("/api/incidents?" + params.toString());
    const data = await res.json();
    resultsCount.textContent = data.count + (data.count === 1 ? " resultado" : " resultados");

    tbody.textContent = "";
    data.items.forEach((inc) => {
      const tr = document.createElement("tr");
      if (inc.id === selectedIncidentId) tr.classList.add("selected");
      tr.addEventListener("click", () => selectIncident(inc.id));

      const tdCode = document.createElement("td");
      tdCode.textContent = inc.code;

      const tdTitle = document.createElement("td");
      tdTitle.textContent = inc.title;

      const tdCat = document.createElement("td");
      tdCat.textContent = inc.category;

      const tdSev = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "badge " + inc.severity.toLowerCase();
      badge.textContent = inc.severity;
      tdSev.appendChild(badge);

      const tdStatus = document.createElement("td");
      const st = document.createElement("span");
      st.className = "status-tag";
      st.textContent = inc.status;
      tdStatus.appendChild(st);

      const tdAssignee = document.createElement("td");
      tdAssignee.textContent = inc.assignee;

      tr.append(tdCode, tdTitle, tdCat, tdSev, tdStatus, tdAssignee);
      tbody.appendChild(tr);
    });

    if (selectedIncidentId === null && data.items.length > 0) {
      selectIncident(data.items[0].id);
    }
  }

  async function selectIncident(id) {
    selectedIncidentId = id;
    const res = await fetch("/api/incidents/" + id);
    if (!res.ok) return;
    const inc = await res.json();

    detailTitle.textContent = inc.title;
    detailCode.textContent = inc.code;
    detailBody.classList.remove("hidden");

    detailMeta.textContent =
      `Categoria: ${inc.category}  |  Gravidade: ${inc.severity}  |  Status: ${inc.status}  |  Ocorrido em: ${inc.occurred_at}  |  Responsável: ${inc.assignee}`;
    detailDescription.textContent = inc.description;
    detailEvidence.textContent = inc.evidence || "Nenhuma evidência anexada.";
    newStatusSelect.value = inc.status;

    timelineList.textContent = "";
    inc.timeline.forEach((ev) => {
      const li = document.createElement("li");
      const head = document.createElement("div");
      head.className = "timeline-head";
      head.textContent = `${ev.action_type} • ${ev.author} • ${ev.created_at}`;
      const body = document.createElement("div");
      body.textContent = ev.notes;
      li.append(head, body);
      timelineList.appendChild(li);
    });
  }

  document.getElementById("create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const feedback = document.getElementById("form-feedback");
    const payload = {
      title: document.getElementById("inc-title").value,
      category: incCategory.value,
      severity: document.getElementById("inc-severity").value,
      occurred_at: incOccurred.value,
      assignee: document.getElementById("inc-assignee").value,
      description: document.getElementById("inc-description").value,
      evidence: document.getElementById("inc-evidence").value,
    };

    const res = await fetch("/api/incidents", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (res.ok) {
      const created = await res.json();
      e.target.reset();
      feedback.textContent = `Incidente ${created.code} registrado com sucesso.`;
      selectedIncidentId = created.id;
      await Promise.all([loadStats(), loadIncidents()]);
      await selectIncident(created.id);
    } else {
      feedback.textContent = "Erro ao registrar incidente. Verifique os campos.";
    }
  });

  document.getElementById("status-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!selectedIncidentId) return;
    const payload = {
      status: newStatusSelect.value,
      author: document.getElementById("status-author").value,
      notes: document.getElementById("status-notes").value,
    };
    const res = await fetch(`/api/incidents/${selectedIncidentId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      document.getElementById("status-notes").value = "";
      await Promise.all([loadStats(), loadIncidents(), selectIncident(selectedIncidentId)]);
    }
  });

  document.getElementById("action-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!selectedIncidentId) return;
    const payload = {
      action_type: document.getElementById("action-type").value,
      author: document.getElementById("action-author").value,
      notes: document.getElementById("action-notes").value,
    };
    const res = await fetch(`/api/incidents/${selectedIncidentId}/actions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      document.getElementById("action-notes").value = "";
      await selectIncident(selectedIncidentId);
    }
  });

  [filterQ, filterCategory, filterSeverity, filterStatus].forEach((el) => {
    el.addEventListener("input", loadIncidents);
    el.addEventListener("change", loadIncidents);
  });

  // Set default datetime-local value
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  incOccurred.value = now.toISOString().slice(0, 16);

  loadMeta().then(() => Promise.all([loadStats(), loadIncidents()]));
})();
