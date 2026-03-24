const state = {
  page: 1,
  pageSize: 25,
  sort: "score_desc",
  selectedJobHash: null,
  total: 0,
  items: [],
  defaultKeywords: [],
};

const refs = {
  metricCaptured: document.getElementById("metricCaptured"),
  metricValid: document.getElementById("metricValid"),
  metricDiscarded: document.getElementById("metricDiscarded"),
  metricTop: document.getElementById("metricTop"),
  topDayCount: document.getElementById("topDayCount"),
  freshCount: document.getElementById("freshCount"),
  sourceChart: document.getElementById("sourceChart"),
  avgScoreChart: document.getElementById("avgScoreChart"),
  discardChart: document.getElementById("discardChart"),
  timelineChart: document.getElementById("timelineChart"),
  heatmapChart: document.getElementById("heatmapChart"),
  topJobsList: document.getElementById("topJobsList"),
  jobsTableBody: document.getElementById("jobsTableBody"),
  jobDetail: document.getElementById("jobDetail"),
  filtersForm: document.getElementById("filtersForm"),
  resetFiltersBtn: document.getElementById("resetFiltersBtn"),
  sortSelect: document.getElementById("sortSelect"),
  tableMeta: document.getElementById("tableMeta"),
  pageLabel: document.getElementById("pageLabel"),
  prevPageBtn: document.getElementById("prevPageBtn"),
  nextPageBtn: document.getElementById("nextPageBtn"),
  runsList: document.getElementById("runsList"),
  runPipelineBtn: document.getElementById("runPipelineBtn"),
  downloadExportBtn: document.getElementById("downloadExportBtn"),
  reprocessBtn: document.getElementById("reprocessBtn"),
  runStatusDot: document.getElementById("runStatusDot"),
  searchProfileInput: document.getElementById("searchProfileInput"),
  saveProfileBtn: document.getElementById("saveProfileBtn"),
  resetProfileBtn: document.getElementById("resetProfileBtn"),
  defaultKeywordCloud: document.getElementById("defaultKeywordCloud"),
};

function formatDate(value) {
  if (!value) return "Sem data";
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

function escapeHtml(value) {
  return (value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function parseKeywords(value) {
  return value
    .split(/\r?\n|,|;/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function engineLabel(isValid) {
  return isValid ? "Aprovada pelo motor" : "Fora do criterio";
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Falha inesperada." }));
    throw new Error(error.detail || "Falha inesperada.");
  }
  return response.json();
}

function renderBarChart(container, items, valueKey = "total", labelKey = "label") {
  if (!items.length) {
    container.innerHTML = `<p class="muted">Sem dados suficientes.</p>`;
    return;
  }
  const max = Math.max(...items.map((item) => Number(item[valueKey] || 0)), 1);
  container.innerHTML = items
    .map((item) => {
      const value = Number(item[valueKey] || 0);
      const width = Math.max((value / max) * 100, 4);
      return `
        <div class="bar-row">
          <span>${escapeHtml(item[labelKey])}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div>
          <strong>${value}</strong>
        </div>
      `;
    })
    .join("");
}

function renderTimeline(items) {
  if (!items.length) {
    refs.timelineChart.innerHTML = `<p class="muted">Sem historico suficiente.</p>`;
    return;
  }
  const max = Math.max(...items.map((item) => Number(item.total || 0)), 1);
  refs.timelineChart.innerHTML = items
    .map((item) => {
      const height = Math.max((Number(item.total || 0) / max) * 140, 12);
      return `
        <div class="timeline-bar">
          <strong>${item.total}</strong>
          <div class="timeline-bar-fill" style="height:${height}px"></div>
          <span class="timeline-label">${item.bucket.slice(5)}</span>
        </div>
      `;
    })
    .join("");
}

function renderHeatmap(items) {
  if (!items.length) {
    refs.heatmapChart.innerHTML = `<p class="muted">Sem eventos recentes.</p>`;
    return;
  }
  const max = Math.max(...items.map((item) => Number(item.total || 0)), 1);
  refs.heatmapChart.innerHTML = items
    .map((item) => {
      const intensity = Number(item.total || 0) / max;
      const alpha = 0.18 + intensity * 0.82;
      return `<div class="heat-cell" title="Dia ${item.weekday}, hora ${item.hour}: ${item.total}" style="background:rgba(11,110,153,${alpha.toFixed(2)})">${item.total}</div>`;
    })
    .join("");
}

function renderTopJobs(items) {
  refs.topJobsList.innerHTML = items.length
    ? items
        .map(
          (item) => `
        <div class="stack-item" data-job-hash="${item.job_hash}">
          <strong>${escapeHtml(item.title)}</strong>
          <span>${escapeHtml(item.company_name)} | ${escapeHtml(item.source_label)} | score ${item.score}</span>
          <span class="muted">${formatDate(item.published_at)}</span>
        </div>
      `,
        )
        .join("")
    : `<p class="muted">Nenhuma vaga ranqueada ainda.</p>`;

  refs.topJobsList.querySelectorAll("[data-job-hash]").forEach((node) => {
    node.addEventListener("click", () => loadJob(node.dataset.jobHash));
  });
}

function renderRuns(runs) {
  refs.runStatusDot.style.background = runs.some((run) => run.status === "running") ? "var(--accent)" : "var(--success)";
  refs.runsList.innerHTML = runs.length
    ? runs
        .map(
          (run) => `
        <article class="run-card">
          <strong>${run.run_id}</strong>
          <p class="muted">${formatDate(run.started_at)} | ${run.status}</p>
          <p class="muted">Capturadas ${run.counts?.collected ?? 0} | Aprovadas ${run.counts?.valid_jobs ?? 0}</p>
        </article>
      `,
        )
        .join("")
    : `<p class="muted">Sem execucoes registradas.</p>`;
}

function currentFilters() {
  const data = new FormData(refs.filtersForm);
  const params = new URLSearchParams();
  for (const [key, value] of data.entries()) {
    if (!value) continue;
    if (key === "remote_br") {
      params.set(key, "true");
      continue;
    }
    if (key === "engine_state" && value === "all") {
      continue;
    }
    params.set(key, value.toString());
  }
  if (!data.get("remote_br")) params.delete("remote_br");
  params.set("page", state.page.toString());
  params.set("page_size", state.pageSize.toString());
  params.set("sort", state.sort);
  return params;
}

function renderSearchProfile(keywords, defaultKeywords) {
  state.defaultKeywords = defaultKeywords;
  refs.searchProfileInput.value = keywords.join("\n");
}

async function loadSearchProfile() {
  const profile = await fetchJson("/api/preferences/search-profile");
  renderSearchProfile(profile.keywords, profile.default_keywords);
}

async function saveSearchProfile() {
  const keywords = parseKeywords(refs.searchProfileInput.value);
  const payload = await fetchJson("/api/preferences/search-profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ keywords }),
  });
  refs.searchProfileInput.value = payload.keywords.join("\n");
}

async function loadSummary() {
  const summary = await fetchJson("/api/summary");
  refs.metricCaptured.textContent = summary.totals.capturadas;
  refs.metricValid.textContent = summary.totals.validas;
  refs.metricDiscarded.textContent = summary.totals.descartadas;
  refs.metricTop.textContent = summary.totals.top_opportunities;
  refs.topDayCount.textContent = summary.top_jobs.length;
  refs.freshCount.textContent = summary.by_window.find((item) => item.label === "24h")?.total ?? 0;
  renderBarChart(refs.sourceChart, summary.by_source);
  renderBarChart(refs.avgScoreChart, summary.avg_score_by_source, "average_score");
  renderBarChart(
    refs.discardChart,
    summary.discard_rates.map((item) => ({
      label: item.label,
      total: item.total ? Math.round((item.discarded / item.total) * 100) : 0,
    })),
  );
  renderTimeline(summary.timeline);
  renderHeatmap(summary.recent_heatmap);
  renderTopJobs(summary.top_jobs);
  renderRuns(summary.latest_runs);
  if (summary.latest_export_path) {
    refs.downloadExportBtn.href = "/api/export/latest";
  }
}

async function loadJobs() {
  refs.jobsTableBody.innerHTML = `<tr><td colspan="6" class="table-empty">Carregando vagas...</td></tr>`;
  const payload = await fetchJson(`/api/jobs?${currentFilters().toString()}`);
  state.items = payload.items;
  state.total = payload.total;
  refs.tableMeta.textContent = `${payload.total} resultados`;
  refs.pageLabel.textContent = `Pagina ${state.page}`;

  if (!payload.items.length) {
    refs.jobsTableBody.innerHTML = `<tr><td colspan="6" class="table-empty">Nenhuma vaga encontrada com os filtros atuais.</td></tr>`;
    refs.jobDetail.innerHTML = `Selecione uma vaga para ver justificativa, metadados e atualizar o status.`;
    return;
  }

  refs.jobsTableBody.innerHTML = payload.items
    .map(
      (job) => `
      <tr data-job-hash="${job.job_hash}" class="${job.job_hash === state.selectedJobHash ? "is-selected" : ""}">
        <td>
          <strong>${escapeHtml(job.title)}</strong>
          <div class="muted">${escapeHtml(job.company_name)} | ${escapeHtml(job.source_label)}</div>
        </td>
        <td>${escapeHtml(job.company_name)}</td>
        <td><span class="engine-badge ${job.is_valid ? "engine-approved" : "engine-excluded"}">${engineLabel(job.is_valid)}</span></td>
        <td><span class="score-pill">${job.score}</span></td>
        <td>${formatDate(job.published_at || job.collected_at)}</td>
        <td><span class="status-badge">${escapeHtml(job.status)}</span></td>
      </tr>
    `,
    )
    .join("");

  refs.jobsTableBody.querySelectorAll("[data-job-hash]").forEach((row) => {
    row.addEventListener("click", () => loadJob(row.dataset.jobHash));
  });

  if (!state.selectedJobHash && payload.items[0]) {
    await loadJob(payload.items[0].job_hash);
  }
}

async function loadJob(jobHash) {
  state.selectedJobHash = jobHash;
  const job = await fetchJson(`/api/jobs/${jobHash}`);
  refs.jobsTableBody.querySelectorAll("tr").forEach((row) => {
    row.classList.toggle("is-selected", row.dataset.jobHash === jobHash);
  });
  refs.jobDetail.innerHTML = `
    <div class="detail-head">
      <p class="eyebrow">${escapeHtml(job.source_label)} | ${escapeHtml(job.company_name)}</p>
      <h3>${escapeHtml(job.title)}</h3>
      <p class="muted">${escapeHtml(job.description_summary || "Sem resumo disponivel.")}</p>
    </div>
    <div class="detail-grid">
      <div class="detail-chip"><strong>Motor</strong><br>${engineLabel(job.is_valid)}</div>
      <div class="detail-chip"><strong>Score</strong><br>${job.score} pontos</div>
      <div class="detail-chip"><strong>Gestao</strong><br>${escapeHtml(job.status)}</div>
      <div class="detail-chip"><strong>Publicado</strong><br>${formatDate(job.published_at || job.collected_at)}</div>
      <div class="detail-chip"><strong>Remoto BR</strong><br>${job.remote_br ? "Sim" : "Nao"}</div>
      <div class="detail-chip"><strong>Dominio</strong><br>${escapeHtml(job.company_domain || "Nao identificado")}</div>
    </div>
    <div class="detail-meta">
      <a class="btn btn-secondary" href="${job.detail_url}" target="_blank" rel="noreferrer">Abrir vaga</a>
      <span class="muted">${escapeHtml(job.score_summary || "Sem detalhamento de score.")}</span>
      <span class="muted">Termos match: ${escapeHtml((job.keywords_matched || []).join(", ") || "nenhum")}</span>
    </div>
    <section>
      <h4>Detalhamento do score</h4>
      <div class="detail-breakdown">
        ${(job.score_breakdown || []).length
          ? job.score_breakdown
              .map(
                (item) => `
              <div class="break-item">
                <strong>${escapeHtml(item.label)} | +${item.points}</strong>
                <div class="muted">${escapeHtml(item.evidence)}</div>
              </div>
            `,
              )
              .join("")
          : `<p class="muted">Nenhuma regra de score aplicada.</p>`}
      </div>
    </section>
    <section>
      <h4>Decisao do motor</h4>
      <div class="detail-breakdown">
        ${(job.filter_reasons || []).length
          ? job.filter_reasons.map((reason) => `<div class="break-item">${escapeHtml(reason)}</div>`).join("")
          : `<p class="muted">A vaga passou nas regras tecnicas atuais.</p>`}
      </div>
    </section>
    <section>
      <h4>Gestao operacional</h4>
      <form id="jobUpdateForm" class="filters-form detail-form">
        <select name="status">
          <option value="nova" ${job.status === "nova" ? "selected" : ""}>Nova</option>
          <option value="em_analise" ${job.status === "em_analise" ? "selected" : ""}>Em analise</option>
          <option value="aplicada" ${job.status === "aplicada" ? "selected" : ""}>Aplicada</option>
          <option value="acompanhar" ${job.status === "acompanhar" ? "selected" : ""}>Acompanhar</option>
          <option value="descartada" ${job.status === "descartada" ? "selected" : ""}>Descartada</option>
        </select>
        <textarea name="notes" placeholder="Observacao manual">${escapeHtml(job.notes || "")}</textarea>
        <div class="form-actions">
          <button class="btn btn-primary" type="submit">Salvar</button>
        </div>
      </form>
    </section>
  `;

  document.getElementById("jobUpdateForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    await fetchJson(`/api/jobs/${jobHash}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        status: formData.get("status"),
        notes: formData.get("notes"),
      }),
    });
    await loadJobs();
    await loadSummary();
  });
}

async function loadRuns() {
  const runs = await fetchJson("/api/runs");
  renderRuns(runs);
}

async function triggerPipeline() {
  try {
    refs.runPipelineBtn.disabled = true;
    refs.runPipelineBtn.textContent = "Agendando...";
    const keywords = parseKeywords(refs.searchProfileInput.value);
    await fetchJson("/api/pipeline/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ keywords }),
    });
    refs.runPipelineBtn.textContent = "Coleta agendada";
    setTimeout(async () => {
      refs.runPipelineBtn.disabled = false;
      refs.runPipelineBtn.textContent = "Rodar com busca ativa";
      await Promise.all([loadSummary(), loadRuns(), loadJobs()]);
    }, 2500);
  } catch (error) {
    alert(error.message);
    refs.runPipelineBtn.disabled = false;
    refs.runPipelineBtn.textContent = "Rodar com busca ativa";
  }
}

async function reprocessBase() {
  try {
    refs.reprocessBtn.disabled = true;
    refs.reprocessBtn.textContent = "Reprocessando...";
    await fetchJson("/api/pipeline/reprocess", { method: "POST" });
    await Promise.all([loadSummary(), loadJobs()]);
  } catch (error) {
    alert(error.message);
  } finally {
    refs.reprocessBtn.disabled = false;
    refs.reprocessBtn.textContent = "Reprocessar base";
  }
}

function appendKeyword(keyword) {
  const current = parseKeywords(refs.searchProfileInput.value);
  if (current.includes(keyword)) return;
  current.push(keyword);
  refs.searchProfileInput.value = current.join("\n");
}

function attachEvents() {
  refs.filtersForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    state.page = 1;
    await loadJobs();
  });

  refs.resetFiltersBtn.addEventListener("click", async () => {
    refs.filtersForm.reset();
    refs.filtersForm.elements.engine_state.value = "all";
    state.page = 1;
    await loadJobs();
  });

  refs.sortSelect.addEventListener("change", async (event) => {
    state.sort = event.target.value;
    await loadJobs();
  });

  refs.prevPageBtn.addEventListener("click", async () => {
    if (state.page <= 1) return;
    state.page -= 1;
    await loadJobs();
  });

  refs.nextPageBtn.addEventListener("click", async () => {
    if (state.page * state.pageSize >= state.total) return;
    state.page += 1;
    await loadJobs();
  });

  refs.runPipelineBtn.addEventListener("click", triggerPipeline);
  refs.reprocessBtn.addEventListener("click", reprocessBase);
  refs.saveProfileBtn.addEventListener("click", saveSearchProfile);
  refs.resetProfileBtn.addEventListener("click", () => {
    refs.searchProfileInput.value = state.defaultKeywords.join("\n");
  });

  refs.defaultKeywordCloud.querySelectorAll("[data-keyword]").forEach((button) => {
    button.addEventListener("click", () => appendKeyword(button.dataset.keyword));
  });
}

async function init() {
  attachEvents();
  await loadSearchProfile();
  await Promise.all([loadSummary(), loadJobs(), loadRuns()]);
  setInterval(loadRuns, 15000);
}

init().catch((error) => {
  console.error(error);
  refs.jobsTableBody.innerHTML = `<tr><td colspan="6" class="table-empty">Falha ao carregar dados: ${escapeHtml(error.message)}</td></tr>`;
});
