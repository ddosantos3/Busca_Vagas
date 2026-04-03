const refs = {
  shell: document.getElementById("appShell"),
  filtersForm: document.getElementById("filtersForm"),
  sourceFilter: document.querySelector('#filtersForm select[name="source"]'),
  resetFiltersBtn: document.getElementById("resetFiltersBtn"),
  sortSelect: document.getElementById("sortSelect"),
  tableMeta: document.getElementById("tableMeta"),
  pageLabel: document.getElementById("pageLabel"),
  prevPageBtn: document.getElementById("prevPageBtn"),
  nextPageBtn: document.getElementById("nextPageBtn"),
  jobsTableBody: document.getElementById("jobsTableBody"),
  jobDetail: document.getElementById("jobDetail"),
  runPipelineBtn: document.getElementById("runPipelineBtn"),
  downloadExportBtn: document.getElementById("downloadExportBtn"),
  searchQueryInput: document.getElementById("searchQueryInput"),
  lastRunSummary: document.getElementById("lastRunSummary"),
  metricCaptured: document.getElementById("metricCaptured"),
  selectedSourcesCount: document.getElementById("selectedSourcesCount"),
  lastUpdatedLabel: document.getElementById("lastUpdatedLabel"),
};

const state = {
  page: 1,
  pageSize: 25,
  sort: "recent_desc",
  total: 0,
  selectedJobHash: null,
  activeRunId: refs.shell?.dataset.lastRunId || "",
};

function ensureRequiredRefs() {
  const required = [
    "shell",
    "filtersForm",
    "resetFiltersBtn",
    "sortSelect",
    "jobsTableBody",
    "jobDetail",
    "runPipelineBtn",
    "searchQueryInput",
    "lastRunSummary",
    "sourceFilter",
    "metricCaptured",
    "selectedSourcesCount",
    "lastUpdatedLabel",
  ];
  const missing = required.filter((key) => !refs[key]);
  if (missing.length) {
    throw new Error(`Campos ausentes no dashboard: ${missing.join(", ")}`);
  }
}

function formatDate(value) {
  if (!value) return "--";
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function updateSelectedSourcesCount() {
  const availableSources = Math.max((refs.sourceFilter?.options.length || 1) - 1, 0);
  refs.selectedSourcesCount.textContent = String(availableSources);
}

function setRunSummary(message, tone = "idle") {
  refs.lastRunSummary.dataset.state = tone;
  refs.lastRunSummary.textContent = message;
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Falha inesperada." }));
    throw new Error(error.detail || "Falha inesperada.");
  }
  return response.json();
}

function currentFilters() {
  if (!state.activeRunId) {
    return null;
  }
  const data = new FormData(refs.filtersForm);
  const params = new URLSearchParams();
  params.set("run_id", state.activeRunId);
  params.set("page", String(state.page));
  params.set("page_size", String(state.pageSize));
  params.set("sort", state.sort);

  for (const [key, value] of data.entries()) {
    if (!value) continue;
    if (key === "remote_br") {
      params.set("remote_br", "true");
      continue;
    }
    params.set(key, value.toString());
  }

  if (!data.get("remote_br")) {
    params.delete("remote_br");
  }
  return params;
}

function setEmptyTable(message) {
  refs.jobsTableBody.innerHTML = `<tr><td colspan="5" class="table-empty">${escapeHtml(message)}</td></tr>`;
}

function resetDetail() {
  refs.jobDetail.innerHTML = "Selecione uma vaga para ver publicacao, site real, remoto BR e abrir a oportunidade no site original.";
  refs.jobDetail.classList.add("empty-state");
}

function updateRunMetrics({ total = 0, endedAt = null, statusMessage = null, summaryMessage = null, tone = "idle" }) {
  refs.metricCaptured.textContent = String(total);
  refs.lastUpdatedLabel.textContent = formatDate(endedAt);
  if (summaryMessage) {
    setRunSummary(statusMessage ? `${summaryMessage}. ${statusMessage}` : summaryMessage, tone);
  }
}

function renderJobsPayload(payload) {
  state.total = payload.total;
  refs.metricCaptured.textContent = String(payload.total);
  refs.tableMeta.textContent = `${payload.total} resultado(s)`;
  refs.pageLabel.textContent = `Pagina ${state.page}`;
  if (!payload.items.some((job) => job.job_hash === state.selectedJobHash)) {
    state.selectedJobHash = null;
  }
  if (refs.lastUpdatedLabel.textContent === "--" && payload.items[0]) {
    refs.lastUpdatedLabel.textContent = formatDate(payload.items[0].collected_at || payload.items[0].published_at);
  }

  if (!payload.items.length) {
    setEmptyTable("Nenhuma vaga encontrada para a busca atual com os filtros selecionados.");
    resetDetail();
    return;
  }

  refs.jobsTableBody.innerHTML = payload.items
    .map(
      (job) => `
        <tr data-job-hash="${job.job_hash}" class="${job.job_hash === state.selectedJobHash ? "is-selected" : ""}">
          <td>
            <strong>${escapeHtml(job.title)}</strong>
            <div class="muted">${escapeHtml(job.location_text || "Localidade nao informada")}</div>
          </td>
          <td>${escapeHtml(job.company_name)}</td>
          <td>${escapeHtml(job.source_label)}</td>
          <td>${formatDate(job.published_at || job.collected_at)}</td>
          <td>${job.remote_br ? "Sim" : "Nao"}</td>
        </tr>
      `,
    )
    .join("");

  refs.jobsTableBody.querySelectorAll("[data-job-hash]").forEach((row) => {
    row.addEventListener("click", () => loadJob(row.dataset.jobHash));
  });
}

async function loadJobs() {
  const params = currentFilters();
  if (!params) {
    setEmptyTable("Inicie uma busca para carregar vagas.");
    refs.tableMeta.textContent = "0 resultado(s)";
    refs.pageLabel.textContent = "Pagina 1";
    resetDetail();
    updateRunMetrics({ total: 0, endedAt: null });
    return;
  }

  setEmptyTable("Carregando vagas...");
  const payload = await fetchJson(`/api/jobs?${params.toString()}`);
  renderJobsPayload(payload);
  if (!state.selectedJobHash && payload.items[0]) {
    await loadJob(payload.items[0].job_hash);
  }
}

async function loadJob(jobHash) {
  state.selectedJobHash = jobHash;
  const job = await fetchJson(`/api/jobs/${jobHash}`);
  refs.jobsTableBody.querySelectorAll("tr[data-job-hash]").forEach((row) => {
    row.classList.toggle("is-selected", row.dataset.jobHash === jobHash);
  });

  refs.jobDetail.classList.remove("empty-state");
  const siteUrl = job.detail_url || "";
  const siteLabel = siteUrl || "Link nao informado";
  refs.jobDetail.innerHTML = `
    <div class="detail-head">
      <p class="eyebrow">${escapeHtml(job.source_label)} | ${escapeHtml(job.company_name)}</p>
      <h3>${escapeHtml(job.title)}</h3>
      <p class="muted">${escapeHtml(job.description_summary || "Sem resumo disponivel.")}</p>
    </div>
    <div class="detail-grid">
      <div class="detail-chip"><strong>Publicado</strong><br>${formatDate(job.published_at || job.collected_at)}</div>
      <div class="detail-chip"><strong>Remoto BR</strong><br>${job.remote_br ? "Sim" : "Nao"}</div>
      <div class="detail-chip detail-chip-full"><strong>Site real da vaga</strong><br>${siteUrl ? `<a href="${siteUrl}" target="_blank" rel="noreferrer">${escapeHtml(siteLabel)}</a>` : escapeHtml(siteLabel)}</div>
    </div>
    <div class="detail-meta">
      ${siteUrl ? `<a class="btn btn-primary" href="${siteUrl}" target="_blank" rel="noreferrer">Abrir vaga no site real</a>` : ""}
    </div>
  `;
}

function applyRunResponse(payload) {
  state.activeRunId = payload.run_id;
  refs.shell.dataset.lastRunId = payload.run_id;
  state.page = 1;
  state.selectedJobHash = null;
  refs.selectedSourcesCount.textContent = String(payload.sources?.length ?? Math.max((refs.sourceFilter?.options.length || 1) - 1, 0));
  updateRunMetrics({
    total: payload.total,
    endedAt: payload.ended_at,
    statusMessage: `Busca concluida. ${payload.total} vaga(s) encontradas para "${payload.query}".`,
    summaryMessage: `Ultima busca ${formatDate(payload.ended_at)} | ${payload.total} vaga(s) em ${payload.sources?.length ?? 0} fonte(s)`,
    tone: payload.status === "success" ? "success" : payload.status === "partial" ? "warn" : "error",
  });
  renderJobsPayload(payload);
  if (payload.items[0]) {
    loadJob(payload.items[0].job_hash).catch((error) => setRunSummary(error.message, "error"));
  } else {
    resetDetail();
  }
}

async function triggerSearch() {
  const query = refs.searchQueryInput.value.trim();

  if (!query) {
    setRunSummary("Digite a vaga desejada antes de iniciar a busca.", "error");
    refs.searchQueryInput.focus();
    return;
  }

  try {
    refs.runPipelineBtn.disabled = true;
    refs.runPipelineBtn.textContent = "Buscando...";
    setRunSummary("Busca em andamento...", "loading");
    const payload = await fetchJson("/api/pipeline/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    applyRunResponse(payload);
  } catch (error) {
    setRunSummary(error.message, "error");
  } finally {
    refs.runPipelineBtn.disabled = false;
    refs.runPipelineBtn.textContent = "Iniciar busca";
  }
}

function attachEvents() {
  refs.filtersForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    state.page = 1;
    await loadJobs();
  });

  refs.resetFiltersBtn.addEventListener("click", async () => {
    refs.filtersForm.reset();
    state.page = 1;
    await loadJobs();
  });

  refs.sortSelect.addEventListener("change", async (event) => {
    state.sort = event.target.value;
    state.page = 1;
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

  refs.runPipelineBtn.addEventListener("click", triggerSearch);
  refs.searchQueryInput.addEventListener("keydown", async (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      await triggerSearch();
    }
  });
}

async function init() {
  ensureRequiredRefs();
  attachEvents();
  updateSelectedSourcesCount();
  resetDetail();
  if (state.activeRunId) {
    setRunSummary("Recuperando ultima busca...", "loading");
    await loadJobs();
    setRunSummary("Ultima busca carregada. Ajuste os filtros ou inicie uma nova.", "idle");
    return;
  }
  setRunSummary("Nenhuma busca executada", "idle");
  setEmptyTable("Inicie uma busca para carregar vagas.");
}

init().catch((error) => {
  console.error(error);
  setRunSummary(`Falha ao carregar o dashboard: ${error.message}`, "error");
  setEmptyTable(`Falha ao carregar dados: ${error.message}`);
});
