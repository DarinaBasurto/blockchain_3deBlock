(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const page = document.body.dataset.page || "dashboard";
  const REGISTRO = "REGISTRO";
  let snapshot = null;
  let refreshing = false;
  let chainTimer = null;
  let eventFilter = "all";
  let consensusTab = null;
  let lastConsensusMode = null;

  const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));

  const short = (value, size = 14) => {
    const text = String(value ?? "");
    return text.length > size ? `${text.slice(0, size)}…` : text;
  };
  const num = (value) =>
    Number(value || 0).toLocaleString("es-MX", { maximumFractionDigits: 2 });
  const clock = (ts) =>
    ts ? new Date(ts * 1000).toLocaleTimeString("es-MX", { hour12: false }) : "—";

  async function api(path, options = {}) {
    const response = await fetch(path, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    let data = null;
    try {
      data = await response.json();
    } catch (_) {
      data = { ok: false, mensaje: `Respuesta no JSON (${response.status})` };
    }
    if (!response.ok || data.ok === false) {
      throw new Error(data.mensaje || `Error HTTP ${response.status}`);
    }
    return data;
  }

  function post(path, body) {
    return api(path, { method: "POST", body: JSON.stringify(body || {}) });
  }

  function toast(message, kind = "info") {
    const stack = $("#toast-stack");
    if (!stack) return;
    const item = document.createElement("div");
    const tone = kind === "error" || kind === "success" ? kind : "info";
    item.className = `toast-item toast-${tone}`;
    item.textContent = message;
    stack.appendChild(item);
    window.setTimeout(() => item.remove(), 5000);
  }

  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value ?? "";
  }

  function setResult(id, ok, message) {
    const el = document.getElementById(id);
    if (!el) return;
    el.classList.remove("hidden", "alert-success", "alert-error", "border-success/40", "border-error/40");
    el.classList.add(ok ? "alert-success" : "alert-error", "border", ok ? "border-success/40" : "border-error/40");
    el.textContent = message;
  }

  function setStatus(text, kind = "idle") {
    setText("top-status-text", text);
    const dot = $("#top-status-dot");
    const net = $("#net-dot");
    for (const el of [dot, net]) {
      if (!el) continue;
      el.classList.remove("on", "mining", "error");
      if (kind === "ok") el.classList.add("on");
      if (kind === "mining") el.classList.add("mining");
      if (kind === "error") el.classList.add("error");
    }
    const box = $("#top-status");
    if (box) box.classList.toggle("hidden", false);
  }

  function fillNodeSelect(select, nodes, extra = []) {
    if (!select) return;
    const signature = `${nodes.map((n) => n.id).join(",")}|${extra.join(",")}`;
    if (select.dataset.signature === signature) return;
    const previous = select.value;
    select.innerHTML = "";
    for (const option of extra) {
      const opt = document.createElement("option");
      opt.value = option.value;
      opt.textContent = option.label;
      select.appendChild(opt);
    }
    for (const node of nodes) {
      const opt = document.createElement("option");
      opt.value = node.id;
      opt.textContent = `${node.id} · ${short(node.direccion, 8)}`;
      select.appendChild(opt);
    }
    select.dataset.signature = signature;
    if (previous && Array.from(select.options).some((o) => o.value === previous)) {
      select.value = previous;
    }
  }

  function prepareSelects(s) {
    if (!s?.nodos) return;
    fillNodeSelect($("#tx-emisor"), s.nodos);
    fillNodeSelect($("#tx-receptor"), s.nodos);
    fillNodeSelect($("#zkp-emisor"), s.nodos);
    fillNodeSelect($("#pos-validator"), s.nodos);
    const txEmisor = $("#tx-emisor");
    if (txEmisor && !txEmisor.value && s.nodos[0]) txEmisor.value = s.nodos[0].id;
    const txReceptor = $("#tx-receptor");
    if (txReceptor && s.nodos[1] && txReceptor.value === txEmisor?.value) {
      txReceptor.value = s.nodos[1].id;
    }
    const zkpEmisor = $("#zkp-emisor");
    if (zkpEmisor && !zkpEmisor.value && s.nodos[0]) zkpEmisor.value = s.nodos[0].id;
    const posVal = $("#pos-validator");
    if (posVal && !posVal.value && s.nodos[0]) posVal.value = s.nodos[0].id;
  }

  function updateCommon(s) {
    const cfg = s.config || {};
    setText("side-height", s.altura ?? 0);
    setText("side-mode", String(cfg.modo || "pow").toUpperCase());
    setText("side-nodes", (s.nodos || []).length);
    setText("metric-height", s.altura ?? 0);
    setText("metric-nodes", (s.nodos || []).length);
    setText("metric-mempool", s.mempool ?? 0);
    setText("metric-mode", String(cfg.modo || "pow").toUpperCase());
    const valid = !!s.cadena_valida;
    const validEl = $("#metric-valid");
    if (validEl) {
      validEl.textContent = valid ? "válida" : "inválida";
      validEl.classList.toggle("text-success", valid);
      validEl.classList.toggle("text-error", !valid);
    }
    setText("metric-motivo", s.motivo_invalidez || "sin alteraciones");
    setText("chain-valid", valid ? "válida" : "inválida");
    setText("chain-reason", s.motivo_invalidez || "sin alteraciones");
    const chainValidEl = $("#chain-valid");
    if (chainValidEl) {
      chainValidEl.classList.toggle("text-success", valid);
      chainValidEl.classList.toggle("text-error", !valid);
    }

    if (s.mineria?.activa) setStatus("Minando PoW", "mining");
    else if (cfg.modo === "poa") setStatus("PoA · listo", "ok");
    else if (s.pos && ["APUESTAS", "SORTEO", "CANDIDATO", "VOTACION"].includes(s.pos.estado)) setStatus(`PoS · ${s.pos.estado}`, "mining");
    else setStatus("Listo", "ok");

    const modeWarning = $("#pos-mode-warning");
    if (modeWarning) modeWarning.classList.toggle("hidden", cfg.modo === "pos");
    const poaWarning = $("#poa-mode-warning");
    if (poaWarning) poaWarning.classList.toggle("hidden", cfg.modo === "poa");

    const mineBtn = $("#mine-button");
    if (mineBtn) {
      if (cfg.modo === "poa") mineBtn.textContent = "Ir a PoA";
      else if (cfg.modo === "pos") mineBtn.textContent = "Ir a PoS";
      else mineBtn.textContent = "Iniciar minado";
    }

    prepareSelects(s);
    if (!document.getElementById("config-n")?.dataset.loaded) {
      fillConfig(s);
    }
  }

  function fillConfig(s) {
    const cfg = s?.config;
    if (!cfg) return;
    const n = $("#config-n");
    if (n) n.value = cfg.num_nodes;
    const d = $("#config-difficulty");
    if (d) d.value = cfg.dificultad;
    const m = $("#config-mode");
    if (m) m.value = cfg.modo;
    const seed = $("#config-seed");
    if (seed) seed.value = cfg.semilla || "";
    if (n) n.dataset.loaded = "1";
  }

  function renderRace(s) {
    const list = $("#race-list");
    const nodes = s.nodos || [];
    const maxAttempts = Math.max(1, ...nodes.map((n) => Number(n.intentos || 0)));
    const mining = s.mineria || {};
    setText("race-state", mining.activa ? "minando" : mining.ganador ? `ganador ${mining.ganador}` : "en espera");
    setText("race-attempts", `${num(mining.intentos_totales || 0)} intentos`);
    if (!list) return;
    if (!nodes.length) {
      list.innerHTML = '<p class="text-sm text-base-content/50">Sin nodos.</p>';
      return;
    }
    const ordered = [...nodes].sort((a, b) => (b.intentos || 0) - (a.intentos || 0));
    list.innerHTML = ordered.map((node) => {
      const attempts = Number(node.intentos || 0);
      const width = mining.activa || attempts ? Math.max(2, Math.round((attempts / maxAttempts) * 100)) : 0;
      const winner = mining.ganador === node.id;
      const state = node.estado || "inactivo";
      const badge = winner ? "badge-success" : state === "minando" ? "badge-warning" : "badge-ghost";
      return `
        <div>
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="flex items-center gap-2 font-semibold">${esc(node.id)} <span class="badge ${badge} badge-xs">${esc(state)}</span></span>
            <span class="mono text-base-content/50">${num(attempts)} · ${esc(short(node.ultimo_hash || "—", 12))}</span>
          </div>
          <div class="race-track mt-1.5" role="progressbar" aria-valuemin="0" aria-valuemax="${maxAttempts}" aria-valuenow="${attempts}" aria-label="Intentos de ${esc(node.id)}">
            <div class="race-fill ${winner ? "winner" : ""}" style="width:${width}%"></div>
          </div>
        </div>`;
    }).join("");
  }

  function renderNodes(s) {
    const grid = $("#node-grid");
    const tbody = $("#node-table-body");
    const nodes = s.nodos || [];
    if (grid) {
      grid.innerHTML = nodes.map((node) => `
        <article class="rounded-xl border border-base-300 bg-base-100 p-3">
          <div class="flex items-start justify-between gap-2">
            <div><p class="font-semibold">${esc(node.id)}</p><p class="hash mt-0.5">${esc(short(node.direccion, 18))}</p></div>
            <span class="badge ${node.estado === "ganador" ? "badge-success" : node.estado === "minando" ? "badge-warning" : "badge-ghost"} badge-sm">${esc(node.estado || "inactivo")}</span>
          </div>
          <dl class="mt-3 grid grid-cols-2 gap-2 text-[12px]">
            <div><dt class="text-base-content/45">Altura</dt><dd class="mono">${node.altura ?? 0}</dd></div>
            <div><dt class="text-base-content/45">Mempool</dt><dd class="mono">${node.mempool ?? 0}</dd></div>
            <div><dt class="text-base-content/45">Disponible</dt><dd class="mono">${num(node.disponible)}</dd></div>
            <div><dt class="text-base-content/45">Pendiente</dt><dd class="mono">${num(node.pendiente)}</dd></div>
            <div><dt class="text-base-content/45">Intentos</dt><dd class="mono">${num(node.intentos)}</dd></div>
            <div><dt class="text-base-content/45">Enviado</dt><dd class="mono">${num(node.enviado)}</dd></div>
          </dl>
        </article>`).join("");
    }
    if (tbody) {
      tbody.innerHTML = nodes.map((node) => `
        <tr>
          <td class="font-semibold">${esc(node.id)}</td>
          <td class="hash">${esc(short(node.direccion, 20))}</td>
          <td class="mono">${node.altura ?? 0}</td>
          <td class="mono">${node.mempool ?? 0}</td>
          <td class="mono">${num(node.intentos)}</td>
          <td class="mono">${num(node.disponible)}</td>
          <td class="mono">${num(node.pendiente)}</td>
          <td><span class="badge badge-ghost badge-xs">${esc(node.estado || "inactivo")}</span></td>
        </tr>`).join("");
    }
  }

  function renderRecentBlocks(s) {
    const tbody = $("#recent-blocks-body");
    if (!tbody) return;
    const blocks = [...(s.bloques || [])].reverse();
    if (!blocks.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-center text-base-content/45">Sin bloques todavía.</td></tr>';
      return;
    }
    tbody.innerHTML = blocks.map((block) => {
      const c = block.cabecera || block;
      return `<tr>
        <td class="mono">${c.altura}</td>
        <td class="hash">${esc(short(c.hash, 16))}</td>
        <td>${esc(c.minero ? short(c.minero, 8) : "—")}</td>
        <td>${(block.transacciones || []).length}</td>
        <td><span class="badge badge-outline badge-xs uppercase">${esc(c.consenso || "pow")}</span></td>
      </tr>`;
    }).join("");
  }

  function eventClass(tipo) {
    if (["tx_rejected", "mine_rejected", "mine_timeout", "pos_rejected", "slash", "tamper"].includes(tipo)) return "event-bad";
    if (["block", "mine_win", "pos_accepted", "pos_state", "pos_vote", "poa_block"].includes(tipo)) return "event-block";
    if (tipo.startsWith("reward")) return "event-good";
    if (["config", "reset"].includes(tipo)) return "event-warn";
    return "";
  }

  function eventIcon(tipo) {
    if (tipo.startsWith("reward")) return "R";
    if (tipo.startsWith("tx")) return "TX";
    if (tipo.startsWith("poa")) return "A";
    if (tipo.startsWith("pos")) return "P";
    if (tipo.startsWith("mine") || tipo === "block") return "B";
    if (["slash", "tamper", "tx_rejected"].includes(tipo)) return "!";
    return "·";
  }

  function eventMatches(tipo, filter) {
    if (filter === "all") return true;
    if (filter === "tx") return tipo.startsWith("tx");
    if (filter === "block") return tipo === "block" || tipo.startsWith("mine");
    if (filter === "pos") return tipo.startsWith("pos") || tipo === "slash";
    if (filter === "poa") return tipo.startsWith("poa");
    if (filter === "reward") return tipo.startsWith("reward");
    if (filter === "error") return ["tx_rejected", "mine_rejected", "mine_timeout", "pos_rejected", "slash", "tamper"].includes(tipo);
    return true;
  }

  function renderEvents(events, container, limit = 50, filter = "all") {
    if (!container) return;
    const list = [...(events || [])].filter((e) => eventMatches(e.tipo, filter)).slice(-limit).reverse();
    if (!list.length) {
      container.innerHTML = '<p class="py-8 text-center text-sm text-base-content/45">No hay eventos para este filtro.</p>';
      return;
    }
    container.innerHTML = list.map((event) => `
      <div class="event-row ${eventClass(event.tipo)}">
        <span class="event-icon">${eventIcon(event.tipo)}</span>
        <div class="min-w-0">
          <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
            <span class="text-xs font-semibold">${esc(event.mensaje || event.tipo)}</span>
            <span class="mono text-[10px] text-base-content/40">${clock(event.ts)}</span>
            ${event.nodo ? `<span class="badge badge-ghost badge-xs">${esc(event.nodo)}</span>` : ""}
            ${event.altura != null ? `<span class="badge badge-outline badge-xs">#${event.altura}</span>` : ""}
          </div>
          <p class="mt-1 text-[12px] text-base-content/50">${esc(event.tipo)}${event.datos && Object.keys(event.datos).length ? ` · ${esc(short(JSON.stringify(event.datos), 100))}` : ""}</p>
        </div>
      </div>`).join("");
  }

  function renderPos(s) {
    const pos = s.pos || {};
    const cfg = s.config || {};
    setText("pos-state", pos.estado || "INACTIVO");
    setText("pos-proposer", pos.proponente || "—");
    setText("pos-attempt", pos.intento ?? "—");
    setText("pos-votes-summary", `${num(pos.V)} / ${num(pos.A)}`);
    setText("pos-threshold", pos.estado === "INACTIVO" ? "—" : pos.umbral ? "cumple 3V ≥ 2A" : "no cumple");
    const warning = $("#pos-mode-warning");
    if (warning) warning.classList.toggle("hidden", cfg.modo === "pos");

    const history = pos.historial || [];
    const activeIndex = history.indexOf(pos.estado);
    $$("#pos-steps [data-state]").forEach((badge) => {
      badge.classList.remove("active", "done", "rejected");
      const state = badge.dataset.state;
      if (state === pos.estado) badge.classList.add(pos.estado === "RECHAZADO" || pos.estado === "SUSPENDIDO" ? "rejected" : "active");
      else if (history.includes(state) && (activeIndex < 0 || history.indexOf(state) < activeIndex)) badge.classList.add("done");
    });

    const votes = $("#pos-votes");
    if (votes) {
      votes.innerHTML = Object.entries(pos.votos || {}).length
        ? Object.entries(pos.votos).map(([vid, voto]) => `<div class="flex justify-between"><span>${esc(vid)}</span><span class="badge ${voto === "si" ? "badge-success" : "badge-error"} badge-xs">${esc(voto)}</span></div>`).join("")
        : '<p class="text-base-content/45">Sin votos.</p>';
    }
    const stakes = $("#pos-stakes-list");
    if (stakes) {
      stakes.innerHTML = Object.entries(pos.stakes || {}).length
        ? Object.entries(pos.stakes).map(([vid, monto]) => `<div class="flex justify-between"><span>${esc(vid)}</span><span class="mono">${num(monto)}</span></div>`).join("")
        : '<p class="text-base-content/45">Sin apuestas activas.</p>';
    }
    const hist = $("#pos-history");
    if (hist) {
      hist.innerHTML = (pos.historial || []).map((state) => `<span class="badge badge-ghost badge-xs">${esc(state)}</span>`).join("");
    }
    const cert = $("#pos-cert");
    if (cert) cert.textContent = pos.certificado ? JSON.stringify(pos.certificado, null, 2) : "—";
    setText("pos-cert-status", pos.resultado ? `Resultado: ${pos.resultado}${pos.error ? ` · ${pos.error}` : ""}` : "Aún no hay certificado.");
    const result = $("#pos-result");
    if (result) {
      if (pos.resultado) {
        result.classList.remove("hidden", "alert-success", "alert-error");
        result.classList.add(pos.resultado === "ACEPTADO" ? "alert-success" : "alert-error", "alert");
        result.textContent = pos.resultado === "ACEPTADO"
          ? `Bloque aceptado con V=${num(pos.V)} y A=${num(pos.A)}. Certificado incluido en la cabecera.`
          : `Ronda rechazada: ${pos.error || "umbral no alcanzado"}${pos.castigados?.length ? ` · castigados: ${pos.castigados.join(", ")}` : ""}`;
      } else {
        result.classList.add("hidden");
      }
    }

    const voting = pos.estado === "VOTACION";
    for (const id of ["pos-vote-yes", "pos-vote-no", "pos-vote-all-yes", "pos-vote-all-no", "pos-finalize"]) {
      const el = document.getElementById(id);
      if (el) el.disabled = !voting;
    }
    const start = $("#pos-start");
    if (start) start.disabled = cfg.modo !== "pos" || ["APUESTAS", "SORTEO", "CANDIDATO", "VOTACION"].includes(pos.estado);

    if (pos.estado === "INACTIVO" || pos.estado === "APUESTAS") ensureStakeInputs(s);
    renderPoa(s);
  }

  function showConsensusTab(name) {
    consensusTab = name;
    $$("[data-consensus-tab]").forEach((tab) => {
      const active = tab.dataset.consensusTab === name;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });
    $$("[data-consensus-panel]").forEach((panel) => {
      panel.classList.toggle("hidden", panel.dataset.consensusPanel !== name);
    });
  }

  function renderPoa(s) {
    const poa = s.poa || {};
    const cfg = s.config || {};
    setText("poa-state", poa.estado || "INACTIVO");
    setText("poa-proposer", poa.proponente || "—");
    setText("poa-height", poa.altura ?? "—");
    setText("poa-authorities", (poa.autoridades || []).join(" · ") || "—");
    setText("poa-signatures", (poa.firmas || []).join(" · ") || "—");
    const warning = $("#poa-mode-warning");
    if (warning) warning.classList.toggle("hidden", cfg.modo === "poa");
    const button = $("#poa-block");
    if (button) {
      button.disabled = cfg.modo !== "poa";
      button.textContent = cfg.modo === "poa" ? "Proponer y firmar bloque PoA" : "Activa PoA para proponer";
    }
    const cert = $("#poa-cert");
    if (cert) cert.textContent = poa.certificado ? JSON.stringify(poa.certificado, null, 2) : "—";
    const result = $("#poa-result");
    if (result) {
      if (poa.estado === "ACEPTADO") {
        result.classList.remove("hidden", "alert-error");
        result.classList.add("alert-success", "alert");
        result.textContent = `Bloque ${poa.altura} aceptado. ${poa.proponente} firmó como autoridad de turno.`;
      } else if (poa.estado === "RECHAZADO") {
        result.classList.remove("hidden", "alert-success");
        result.classList.add("alert-error", "alert");
        result.textContent = `Bloque rechazado: ${poa.error || "firma o turno inválido"}.`;
      } else {
        result.classList.add("hidden");
      }
    }
    if (cfg.modo !== lastConsensusMode) {
      lastConsensusMode = cfg.modo;
      showConsensusTab(cfg.modo === "poa" ? "poa" : "pos");
    } else if (consensusTab === null) {
      showConsensusTab("pos");
    }
  }

  function ensureStakeInputs(s) {
    const box = $("#pos-stake-inputs");
    if (!box) return;
    const nodes = s.nodos || [];
    const signature = nodes.map((n) => n.id).join(",");
    if (box.dataset.signature === signature) return;
    const previous = {};
    $$("input[id^='pos-stake-']", box).forEach((input) => { previous[input.dataset.node] = input.value; });
    box.dataset.signature = signature;
    box.innerHTML = nodes.filter((n) => Number(n.disponible) > 0 || ["N0", "N1", "N2"].includes(n.id)).map((node) => `
      <label class="flex items-center gap-3 rounded-xl border border-base-300 p-2.5">
        <span class="w-8 font-mono text-xs font-semibold">${esc(node.id)}</span>
        <input id="pos-stake-${esc(node.id)}" data-node="${esc(node.id)}" type="number" min="0" step="0.01" value="${previous[node.id] ?? (["N0", "N1", "N2"].includes(node.id) ? "100" : "0")}" class="input input-bordered input-sm w-32" aria-label="Apuesta de ${esc(node.id)}">
        <span class="ml-auto text-[12px] text-base-content/45">disp. ${num(node.disponible)}</span>
      </label>`).join("");
  }

  function renderChain(data) {
    const blocks = data.bloques || [];
    const height = blocks.length ? blocks[blocks.length - 1].cabecera.altura : 0;
    setText("chain-height", height);
    setText("chain-count", blocks.length);
    setText("chain-validators", (data.autoridades || []).length || Object.keys(data.validadores || {}).length);
    setText("chain-valid", data.valida ? "válida" : "inválida");
    setText("chain-reason", data.motivo || "sin alteraciones");
    const validEl = $("#chain-valid");
    if (validEl) {
      validEl.classList.toggle("text-success", !!data.valida);
      validEl.classList.toggle("text-error", !data.valida);
    }
    const box = $("#chain-blocks");
    if (!box) return;
    if (!blocks.length) {
      box.innerHTML = '<p class="text-sm text-base-content/50">Sin bloques.</p>';
      return;
    }
    box.innerHTML = [...blocks].reverse().map((block) => {
      const c = block.cabecera;
      const txs = block.transacciones || [];
      const txRows = txs.length ? txs.map((tx) => `
        <tr><td class="hash">${esc(short(tx.tx_id, 16))}</td><td>${esc(tx.proposito)}</td><td class="hash">${esc(short(tx.emisor, 10))}</td><td class="hash">${esc(short(tx.receptor, 10))}</td><td class="mono">${num(tx.monto)}</td></tr>`).join("") : '<tr><td colspan="5" class="text-base-content/45">Sin transacciones.</td></tr>';
      return `
        <details class="rounded-xl border border-base-300" ${c.altura === height ? "open" : ""}>
          <summary class="cursor-pointer list-none p-4">
            <div class="flex flex-wrap items-center gap-2">
              <span class="badge badge-primary badge-sm">#${c.altura}</span>
              <span class="hash">${esc(short(c.hash, 22))}</span>
              <span class="badge badge-outline badge-xs uppercase">${esc(c.consenso)}</span>
              <span class="ml-auto text-[12px] text-base-content/45">${txs.length} tx · ${esc(c.minero ? short(c.minero, 10) : "—")}</span>
            </div>
          </summary>
          <div class="border-t border-base-300 p-4">
            <dl class="grid gap-2 text-[12px] sm:grid-cols-2">
              <div><dt class="text-base-content/45">hash_anterior</dt><dd class="hash break-all">${esc(c.hash_anterior)}</dd></div>
              <div><dt class="text-base-content/45">merkle_root</dt><dd class="hash break-all">${esc(c.merkle_root)}</dd></div>
              <div><dt class="text-base-content/45">timestamp</dt><dd class="mono">${clock(c.timestamp)}</dd></div>
              <div><dt class="text-base-content/45">dificultad / nonce</dt><dd class="mono">${c.dificultad} / ${c.nonce}</dd></div>
              <div><dt class="text-base-content/45">recompensa</dt><dd class="mono">${num(c.recompensa)}</dd></div>
              <div><dt class="text-base-content/45">prueba de consenso</dt><dd class="mono">${c.pos_proof || c.poa_proof ? "sí" : "—"}</dd></div>
            </dl>
            <div class="mt-3 overflow-x-auto">
              <table class="table table-compact table-xs">
                <thead><tr><th>tx_id</th><th>Propósito</th><th>Emisor</th><th>Receptor</th><th>Monto</th></tr></thead>
                <tbody>${txRows}</tbody>
              </table>
            </div>
          </div>
        </details>`;
    }).join("");
    const tamper = $("#tamper-index");
    if (tamper) {
      tamper.max = Math.max(0, height);
      if (Number(tamper.value) > height) tamper.value = height;
    }
  }

  async function refreshChain() {
    if (page !== "cadena") return;
    try {
      const data = await api("/cadena.json");
      renderChain(data);
    } catch (error) {
      toast(error.message, "error");
    }
  }

  function initTheme() {
    const saved = localStorage.getItem("3deblock-theme");
    if (saved === "manifestaDark") document.documentElement.dataset.theme = "manifestaDark";
    const toggle = $("#theme-toggle");
    if (!toggle) return;
    toggle.addEventListener("click", () => {
      const dark = document.documentElement.dataset.theme === "manifestaDark";
      document.documentElement.dataset.theme = dark ? "manifesta" : "manifestaDark";
      localStorage.setItem("3deblock-theme", dark ? "manifesta" : "manifestaDark");
    });
  }

  function initShell() {
    const open = $("#sidebar-open"), close = $("#sidebar-close"), sidebar = $("#sidebar"), backdrop = $("#sidebar-backdrop");
    const show = () => { sidebar?.classList.remove("-translate-x-full"); backdrop?.classList.remove("hidden"); };
    const hide = () => { sidebar?.classList.add("-translate-x-full"); backdrop?.classList.add("hidden"); };
    open?.addEventListener("click", show);
    close?.addEventListener("click", hide);
    backdrop?.addEventListener("click", hide);

    const modal = $("#config-modal");
    $("#open-config")?.addEventListener("click", () => {
      if (snapshot) fillConfig(snapshot);
      modal?.showModal();
    });
    $("#config-form")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const body = {
          num_nodes: Number($("#config-n")?.value),
          dificultad: Number($("#config-difficulty")?.value),
          modo: $("#config-mode")?.value,
          semilla: $("#config-seed")?.value || "",
        };
        await post("/config", body);
        modal?.close();
        toast("Configuración aplicada", "success");
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
    $("#reset-sim")?.addEventListener("click", async () => {
      try {
        await post("/reset", {});
        modal?.close();
        toast("Simulación reiniciada", "success");
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
  }

  function initMine() {
    $$("#mine-button").forEach((button) => {
      button.addEventListener("click", async () => {
        if (snapshot && snapshot.config?.modo !== "pow") {
          window.location.href = "/pos";
          return;
        }
        try {
          const data = await post("/minar", {});
          toast(`Minado iniciado (${data.txs ?? 0} tx)`, "success");
          await refresh();
        } catch (error) {
          toast(error.message, "error");
        }
      });
    });
  }

  function initTxForm() {
    const form = $("#tx-form");
    if (!form) return;
    const proposito = $("#tx-proposito");
    const monto = $("#tx-monto");
    const receptor = $("#tx-receptor");
    const fields = $("#declaration-fields");
    const update = () => {
      const declaration = proposito?.value === "declaracion";
      fields?.classList.toggle("hidden", !declaration);
      if (monto) {
        monto.value = declaration ? "0" : "10";
        monto.disabled = declaration;
      }
      if (receptor) receptor.disabled = declaration;
    };
    proposito?.addEventListener("change", update);
    update();
    const saved = localStorage.getItem("3deblock-zkp");
    if (saved && $("#tx-zkp")) {
      $("#tx-zkp").value = saved;
      localStorage.removeItem("3deblock-zkp");
    }
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const purpose = proposito?.value || "moneda";
        const body = {
          proposito: purpose,
          emisor: $("#tx-emisor")?.value,
          monto: Number(monto?.value || 0),
        };
        if (purpose === "moneda") {
          body.receptor = $("#tx-receptor")?.value;
        } else {
          body.receptor = REGISTRO;
          body.tipo_declaracion = $("#tx-tipo")?.value;
          body.ejercicio = Number($("#tx-ejercicio")?.value || 2026);
          body.contenido = $("#tx-contenido")?.value || "";
          const zkp = $("#tx-zkp")?.value?.trim();
          if (zkp) {
            try { body.zkp = JSON.parse(zkp); }
            catch (_) { throw new Error("La prueba ZKP no es JSON válido"); }
          }
        }
        await post("/transaccion", body);
        setResult("tx-result", true, "Transacción aceptada y difundida al mempool.");
        toast("Transacción aceptada", "success");
        form.reset();
        update();
        await refresh();
      } catch (error) {
        setResult("tx-result", false, error.message);
        toast(error.message, "error");
      }
    });
  }

  function initPos() {
    if (page !== "pos") return;
    $("#pos-start")?.addEventListener("click", async () => {
      try {
        const apuestas = {};
        $$("#pos-stake-inputs input[id^='pos-stake-']").forEach((input) => {
          const value = Number(input.value || 0);
          if (Number.isFinite(value) && value > 0) apuestas[input.dataset.node] = value;
        });
        const data = await post("/pos_round", {
          apuestas,
          deshonesto: $("#pos-dishonest")?.checked || false,
        });
        toast(`Ronda iniciada: ${data.proponente || "proponente"}`, "success");
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
    const vote = async (voto, todos = false) => {
      try {
        const validador = todos ? "todos" : ($("#pos-validator")?.value || "todos");
        await post("/pos_vote", { validador, voto });
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    };
    $("#pos-vote-yes")?.addEventListener("click", () => vote("si"));
    $("#pos-vote-no")?.addEventListener("click", () => vote("no"));
    $("#pos-vote-all-yes")?.addEventListener("click", () => vote("si", true));
    $("#pos-vote-all-no")?.addEventListener("click", () => vote("no", true));
    $("#pos-finalize")?.addEventListener("click", async () => {
      try {
        const data = await post("/pos_finalize", {});
        toast(data.valida ? "Bloque PoS aceptado" : `Rechazado: ${data.motivo || "sin umbral"}`, data.valida ? "success" : "error");
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
    $("#pos-reset")?.addEventListener("click", () => {
      $("#pos-dishonest").checked = false;
      $$("#pos-stake-inputs input[id^='pos-stake-']").forEach((input) => { input.value = ["N0", "N1", "N2"].includes(input.dataset.node) ? "100" : "0"; });
      $("#pos-result")?.classList.add("hidden");
    });
    $$("[data-consensus-tab]").forEach((tab) => {
      tab.addEventListener("click", () => showConsensusTab(tab.dataset.consensusTab || "pos"));
    });
    $("#poa-block")?.addEventListener("click", async () => {
      try {
        const data = await post("/poa_block", {});
        toast(`Bloque PoA ${data.poa?.altura} firmado por ${data.poa?.proponente}`, "success");
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
  }

  function randomHex(bytes = 32) {
    const arr = new Uint8Array(bytes);
    crypto.getRandomValues(arr);
    return Array.from(arr, (b) => b.toString(16).padStart(2, "0")).join("");
  }

  function initZkp() {
    if (page !== "zkp") return;
    const form = $("#zkp-form");
    const proof = $("#zkp-proof");
    const result = $("#zkp-result");
    $("#zkp-random")?.addEventListener("click", () => {
      const input = $("#zkp-secreto");
      if (input) input.value = randomHex();
    });
    form?.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const secret = $("#zkp-secreto")?.value?.trim() || randomHex();
        if ($("#zkp-secreto")) $("#zkp-secreto").value = secret;
        const data = await post("/zkp/prove", {
          emisor: $("#zkp-emisor")?.value,
          contenido: $("#zkp-contenido")?.value || "",
          tipo_declaracion: $("#zkp-tipo")?.value,
          ejercicio: Number($("#zkp-ejercicio")?.value || 2026),
          secreto: secret,
        });
        proof.value = JSON.stringify(data.prueba, null, 2);
        setText("zkp-hash", data.message_hash);
        setResult("zkp-result", true, "Prueba generada. El servidor no devolvió el secreto.");
      } catch (error) {
        setResult("zkp-result", false, error.message);
      }
    });
    const verify = async () => {
      try {
        const parsed = JSON.parse(proof.value || "{}");
        const data = await post("/zkp/verify", {
          prueba: parsed,
          emisor: $("#zkp-emisor")?.value,
        });
        setResult("zkp-result", true, data.mensaje || "La prueba verifica.");
        return true;
      } catch (error) {
        setResult("zkp-result", false, error.message);
        return false;
      }
    };
    $("#zkp-verify")?.addEventListener("click", verify);
    $("#zkp-tamper")?.addEventListener("click", async () => {
      try {
        const parsed = JSON.parse(proof.value || "{}");
        if (!parsed.s) throw new Error("Genera una prueba primero");
        parsed.s = (parsed.s[0] === "a" ? "b" : "a") + parsed.s.slice(1);
        proof.value = JSON.stringify(parsed, null, 2);
        await verify();
      } catch (error) {
        setResult("zkp-result", false, error.message);
      }
    });
    $("#zkp-copy")?.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(proof.value || "");
        toast("Prueba copiada", "success");
      } catch (_) {
        proof?.select();
        document.execCommand("copy");
        toast("Prueba copiada", "success");
      }
    });
    $("#zkp-use")?.addEventListener("click", () => {
      if (!proof.value.trim()) { toast("Genera una prueba primero", "error"); return; }
      localStorage.setItem("3deblock-zkp", proof.value);
      window.location.href = "/";
    });
    if (result) result.classList.add("hidden");
  }

  function initChain() {
    if (page !== "cadena") return;
    $("#chain-refresh")?.addEventListener("click", refreshChain);
    $("#tamper-form")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const data = await post("/alterar", {
          indice: Number($("#tamper-index")?.value || 0),
          campo: $("#tamper-field")?.value || "hash",
        });
        const box = $("#tamper-result");
        if (box) {
          box.classList.remove("hidden");
          box.className = "border-t border-base-300 px-5 py-3 text-sm text-error";
          box.textContent = `Cadena alterada: ${data.motivo || "campo modificado"}. La validación debe fallar.`;
        }
        await refreshChain();
        await refresh();
      } catch (error) {
        toast(error.message, "error");
      }
    });
    refreshChain();
    chainTimer = window.setInterval(refreshChain, 2000);
  }

  function initBitacora() {
    if (page !== "bitacora") return;
    $$(".filter-btn").forEach((button) => {
      button.addEventListener("click", () => {
        eventFilter = button.dataset.filter || "all";
        $$(".filter-btn").forEach((b) => b.classList.toggle("active", b === button));
        if (snapshot) {
          renderEvents(snapshot.eventos, $("#event-list"), 200, eventFilter);
          const count = (snapshot.eventos || []).filter((e) => eventMatches(e.tipo, eventFilter)).length;
          setText("event-count", `${count} ${count === 1 ? "evento" : "eventos"}`);
        }
      });
    });
    $("#event-refresh")?.addEventListener("click", () => refresh());
  }

  function renderPage(s) {
    updateCommon(s);
    if (page === "dashboard") {
      renderRace(s);
      renderRecentBlocks(s);
      renderEvents(s.eventos, $("#recent-events"), 8);
    } else if (page === "red") {
      renderRace(s);
      renderNodes(s);
    } else if (page === "pos") {
      renderPos(s);
    } else if (page === "bitacora") {
      renderEvents(s.eventos, $("#event-list"), 200, eventFilter);
      const count = (s.eventos || []).filter((e) => eventMatches(e.tipo, eventFilter)).length;
      setText("event-count", `${count} ${count === 1 ? "evento" : "eventos"}`);
    }
  }

  async function refresh() {
    if (refreshing) return;
    refreshing = true;
    try {
      const data = await api("/estado");
      snapshot = data;
      renderPage(data);
    } catch (error) {
      setStatus("Error de conexión", "error");
    } finally {
      refreshing = false;
    }
  }

  function initRepaso() {
    const LETRAS = ["A", "B", "C", "D"];
    $$("[data-repaso]").forEach((bloque) => {
      const items = $$(".repaso-item", bloque);
      const scoreEl = $("[data-repaso-score]", bloque);
      const summary = $("[data-repaso-summary]", bloque);

      const actualizar = () => {
        const respondidas = items.filter((li) => li.dataset.respondida);
        const aciertos = respondidas.filter((li) => li.dataset.respondida === "ok").length;
        scoreEl.textContent = String(aciertos);
        if (respondidas.length === items.length) {
          const mensaje = aciertos === items.length
            ? "¡Perfecto! Respondiste todo correctamente."
            : aciertos >= Math.ceil(items.length * 0.7)
              ? "Buen trabajo. Revisa las explicaciones de las que fallaste."
              : "Vale la pena repasar esta sección y volver a intentarlo.";
          summary.textContent = `Resultado: ${aciertos} de ${items.length}. ${mensaje}`;
          summary.classList.remove("hidden");
        } else {
          summary.classList.add("hidden");
        }
      };

      items.forEach((li) => {
        const correcta = Number(li.dataset.correcta);
        const opciones = $$(".repaso-option", li);
        const feedback = $(".repaso-feedback", li);
        const veredicto = $("[data-repaso-verdict]", li);
        opciones.forEach((btn) => {
          btn.addEventListener("click", () => {
            if (li.dataset.respondida) return;
            const elegida = Number(btn.dataset.index);
            const acierto = elegida === correcta;
            li.dataset.respondida = acierto ? "ok" : "error";
            opciones.forEach((o, i) => {
              o.disabled = true;
              o.setAttribute("aria-pressed", String(o === btn));
              if (i === correcta) o.classList.add("is-correct");
              else if (o === btn) o.classList.add("is-wrong");
              else o.classList.add("is-dim");
            });
            veredicto.textContent = acierto
              ? "Correcto."
              : `Incorrecto. La respuesta es la ${LETRAS[correcta]}.`;
            feedback.classList.remove("hidden", "is-correct", "is-wrong");
            feedback.classList.add(acierto ? "is-correct" : "is-wrong");
            actualizar();
          });
        });
      });

      $("[data-repaso-reset]", bloque)?.addEventListener("click", () => {
        items.forEach((li) => {
          delete li.dataset.respondida;
          $$(".repaso-option", li).forEach((o) => {
            o.disabled = false;
            o.setAttribute("aria-pressed", "false");
            o.classList.remove("is-correct", "is-wrong", "is-dim");
          });
          const feedback = $(".repaso-feedback", li);
          feedback.classList.add("hidden");
          feedback.classList.remove("is-correct", "is-wrong");
        });
        actualizar();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initRepaso();
    initTheme();
    initShell();
    initMine();
    initTxForm();
    initPos();
    initZkp();
    initChain();
    initBitacora();
    refresh();
    window.setInterval(refresh, 400);
  });
})();
