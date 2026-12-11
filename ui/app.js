// Cube Control - aggiorna la schermata con i dati che arrivano da Python.
let impost = {
  soglie: { cpu_calda: 80, cpu_critica: 92, gpu_calda: 78, gpu_critica: 87 },
  grafici: { secondi_storico: 120, fps_massimo: 200 },
};

// ---- grafici
const BLU = "#2db4ff", VERDE = "#a6d83a";
const GRAFICI = [
  { id: "g-cpu-uso",  chiave: "cpu.uso",    max: 100,  colore: BLU },
  { id: "g-cpu-temp", chiave: "cpu.temp",   max: 100,  colore: BLU },
  { id: "g-gpu-uso",  chiave: "gpu.uso",    max: 100,  colore: VERDE },
  { id: "g-fps",      chiave: "fps.valore", max: null, colore: VERDE },
  // grafico grande della schermata gioco: prende il colore del gioco
  { id: "g-fps-grande", chiave: "fps.valore", max: null, get colore() { return coloreGioco; } },
];
let tonoGioco = 210;
let coloreGioco = "hsl(210 90% 58%)";       // colore principale della schermata gioco (tema o automatico)
const storico = {};
GRAFICI.forEach(g => { storico[g.chiave] = storico[g.chiave] || []; g.canvas = document.getElementById(g.id); });

// colore con trasparenza, sia per "#rrggbb" sia per "hsl(...)"
function conAlfa(colore, a) {
  if (colore.startsWith("hsl")) return colore.replace(")", ` / ${a})`);
  return colore + Math.round(a * 255).toString(16).padStart(2, "0");
}

function dimensiona() {
  GRAFICI.forEach(g => {
    g.canvas.width = g.canvas.parentElement.clientWidth;
    g.canvas.height = g.canvas.parentElement.clientHeight;
  });
}

function disegna(g) {
  const c = g.canvas, ctx = c.getContext("2d"), w = c.width, h = c.height;
  if (!w || !h) return;
  const colore = g.colore;
  const serie = storico[g.chiave];
  let massimo = g.max;
  if (massimo == null) {                      // FPS: scala automatica
    const base = impost.grafici.fps_massimo || 200;
    const picco = Math.max(0, ...serie.map(v => v || 0));
    massimo = picco > base ? Math.ceil(picco / 100) * 100 : base;
  }
  ctx.clearRect(0, 0, w, h);

  // righe in alto e in basso, come in AIDA64
  ctx.strokeStyle = "rgba(255,255,255,.45)"; ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, 0.5); ctx.lineTo(w, 0.5);
  ctx.moveTo(0, h - 0.5); ctx.lineTo(w, h - 0.5);
  ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.font = "13px Segoe UI, Arial, sans-serif";
  ctx.fillText(String(massimo), 3, 14);
  ctx.fillText("0", 3, h - 4);

  if (serie.length < 2) return;
  const n = Math.max(2, impost.grafici.secondi_storico || 120);
  const passo = w / (n - 1);
  const x0 = w - (serie.length - 1) * passo;      // il dato piu' recente sta a destra
  const y = v => {
    const p = Math.max(0, Math.min(1, (v || 0) / massimo));
    return h - 1 - p * (h - 2);
  };

  ctx.beginPath();
  serie.forEach((v, i) => (i ? ctx.lineTo(x0 + i * passo, y(v)) : ctx.moveTo(x0, y(v))));
  ctx.strokeStyle = colore; ctx.lineWidth = 1.8; ctx.lineJoin = "round"; ctx.stroke();

  ctx.lineTo(x0 + (serie.length - 1) * passo, h - 1); ctx.lineTo(x0, h - 1); ctx.closePath();
  const sf = ctx.createLinearGradient(0, 0, 0, h);
  sf.addColorStop(0, conAlfa(colore, 0.40)); sf.addColorStop(1, conAlfa(colore, 0.03));
  ctx.fillStyle = sf; ctx.fill();
}

// ---- utilita'
function impostazioni(cfg) {
  if (cfg && cfg.soglie) Object.assign(impost.soglie, cfg.soglie);
  if (cfg && cfg.grafici) Object.assign(impost.grafici, cfg.grafici);
}

function prendi(dati, percorso) {
  return percorso.split(".").reduce((o, k) => (o == null ? null : o[k]), dati);
}

function classeTemp(tipo, t) {
  if (t == null) return "";
  if (t >= impost.soglie[tipo + "_critica"]) return "rosso";
  if (t >= impost.soglie[tipo + "_calda"]) return "giallo";
  return "";
}

// Colore delle barre: ogni tipo di barra ha la sua regola (data-tipo-barra nell'HTML).
const GIALLO = "linear-gradient(#ffd23d, #b38600)", ROSSO = "linear-gradient(#ff7a82, #b3202b)";
const TEMP_MIN = 20, TEMP_MAX = 100;             // le barre di temperatura vanno da 20 a 100 gradi

function larghezzaBarra(tipo, v) {
  if (v == null) return 0;
  if (tipo.startsWith("temp-")) return (v - TEMP_MIN) / (TEMP_MAX - TEMP_MIN) * 100;
  return v;                                      // le altre sono gia' percentuali
}

function coloreBarra(tipo, v) {
  if (v == null) return "";
  if (tipo.startsWith("temp-")) {                // temperatura: soglie del componente (Impostazioni)
    const c = classeTemp(tipo.slice(5), v);
    return c === "rosso" ? ROSSO : c === "giallo" ? GIALLO : "";
  }
  if (tipo === "ram") return v >= 95 ? ROSSO : v >= 85 ? GIALLO : "";    // quasi piena: il PC rallenta
  if (tipo === "vram") return v >= 98 ? ROSSO : v >= 90 ? GIALLO : "";   // i giochi la riempiono apposta
  return "";   // utilizzo CPU/GPU: alto non e' un problema (in gioco la GPU al 99% e' giusta)
}

// ---- nomi brevi e logo
function nomiBrevi(dati) {
  const cn = (dati.cpu && dati.cpu.nome) || "";
  const m = /(i[3579]-\w+|Ultra\s*\d\s*\w+|Ryzen\s*\d\s*\w+)/i.exec(cn);
  document.getElementById("cpu-nome").textContent = m ? m[1].toUpperCase().replace(/\s+/g, " ") : (cn || "CPU");
  const s = /i([3579])-/i.exec(cn);
  const logo = document.querySelector(".logo-cpu");
  if (/intel/i.test(cn) || s) {
    document.getElementById("cpu-marca").textContent = "intel";
    document.getElementById("cpu-serie").textContent = s ? "i" + s[1] : "CORE";
    logo.querySelector("b").textContent = "CORE";
  } else if (/ryzen/i.test(cn)) {
    document.getElementById("cpu-marca").textContent = "AMD";
    logo.querySelector("b").textContent = "RYZEN";
    const r = /Ryzen\s*(\d)/i.exec(cn);
    document.getElementById("cpu-serie").textContent = r ? r[1] : "";
  }
  const gn = (dati.gpu && dati.gpu.nome) || "";
  const gm = /(RTX|GTX|RX|ARC)\s*[\w ]+/i.exec(gn);
  document.getElementById("gpu-nome").textContent = gm ? gm[0].toUpperCase() : (gn || "GPU");
  document.getElementById("gpu-serie").textContent = gm ? gm[1].toUpperCase() : "GPU";
}

// ---- schermata gioco: cambia da sola quando parte o finisce un gioco
let modoAttuale = "desktop";
let sessione = { min: null, max: 0, somma: 0, n: 0 };

function tonoDa(testo) {                       // stesso gioco = stesso colore
  let h = 7;
  for (const ch of testo.toLowerCase()) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h % 360;
}
function tempoHMS(sec) {
  const p = n => String(n).padStart(2, "0");
  return `${p(Math.floor(sec / 3600))}:${p(Math.floor(sec % 3600 / 60))}:${p(sec % 60)}`;
}

// ---- temi per gioco (arrivano da Python quando parte un gioco)
let temaGioco = null;      // tema mostrato adesso
let temaReale = null;      // tema del gioco vero (diverso da temaGioco solo durante una prova)
let prova = null;          // { nome, fine, timer, tonoSalvato } mentre si prova un tema

function impostaTema(tema) {                 // chiamata da Python prima che parta la schermata gioco
  temaReale = tema || null;
  if (prova) return;                         // durante una prova lo applico alla fine
  temaGioco = temaReale;
  applicaTema();
}

// prova di un tema dalle Impostazioni: lo mostra per qualche secondo, poi torna a quello vero
function provaTema(tema, nome, secondi) {
  if (prova) { clearTimeout(prova.timer); clearInterval(prova.conta); }
  const tonoSalvato = prova ? prova.tonoSalvato : tonoGioco;
  const fine = Date.now() + secondi * 1000;
  const badge = document.getElementById("g-prova");
  prova = { nome, fine, tonoSalvato,
            timer: setTimeout(fineProva, secondi * 1000),
            conta: setInterval(() => {         // conto alla rovescia, anche se i dati arrivano piano
              badge.textContent = `PROVA TEMA · ${Math.max(0, Math.ceil((fine - Date.now()) / 1000))}s`;
            }, 250) };
  temaGioco = tema;
  applicaTema();
  if (ultimiDati) gestisciGioco(ultimiDati);
  GRAFICI.forEach(disegna);
}

function fineProva() {
  if (!prova) return;
  clearInterval(prova.conta);
  tonoGioco = prova.tonoSalvato;
  document.documentElement.style.setProperty("--h", tonoGioco);
  prova = null;
  document.getElementById("g-prova").hidden = true;
  temaGioco = temaReale;
  applicaTema();
  if (ultimiDati) gestisciGioco(ultimiDati);
  GRAFICI.forEach(disegna);
}

function applicaTema() {
  const vista = document.getElementById("vista-gioco");
  const t = temaGioco;
  const c = (t && t.colori) || {};
  const imposta = (nome, valore) => valore ? vista.style.setProperty(nome, valore) : vista.style.removeProperty(nome);

  imposta("--acc", c.principale);
  imposta("--bg1", c.sfondo);
  imposta("--bg2", c.sfondo2);
  imposta("--testo", c.testo);
  coloreGioco = c.principale || `hsl(${tonoGioco} 90% 58%)`;

  // immagine di sfondo, scurita
  const sf = document.getElementById("g-sfondo");
  if (t && t.immagine) {
    const s = t.scurisci == null ? 0.55 : t.scurisci;
    sf.style.backgroundImage = `linear-gradient(rgba(0,0,0,${s}), rgba(0,0,0,${s})), url("${t.immagine}")`;
    sf.classList.add("attivo");
  } else {
    sf.classList.remove("attivo");
    sf.style.backgroundImage = "";
  }

  // quali parti mostrare (quello che il tema non nomina resta acceso)
  const mostra = (t && t.mostra) || {};
  vista.querySelectorAll("[data-parte]").forEach(el => {
    el.classList.toggle("nascosto", mostra[el.dataset.parte] === false);
  });
  const nasc = sel => vista.querySelector(sel).classList.contains("nascosto");
  vista.querySelector(".g-fps").classList.toggle("senza-grafico", nasc('[data-parte="fps_grafico"]'));
  [".g-schede", ".g-mem"].forEach(sel => {
    const cont = vista.querySelector(sel);
    const tutti = [...cont.children].every(f => f.classList.contains("nascosto"));
    cont.classList.toggle("nascosto", tutti);
  });
  dimensiona();                               // le parti nascoste/mostrate cambiano la misura dei grafici
  GRAFICI.forEach(disegna);
}

// scelta dal menu: "auto" = cambia da sola, "desktop" = sempre desktop, "gioco" = anteprima gioco
let schermataScelta = "auto";

function gestisciGioco(dati) {
  let gi = dati.gioco || { modo: "desktop" };
  if (schermataScelta === "desktop") gi = { modo: "desktop" };
  if (schermataScelta === "gioco" && gi.modo !== "gioco") gi = { modo: "gioco", nome: "Anteprima", exe: "anteprima", secondi: 0 };
  if (prova) gi = { modo: "gioco", nome: prova.nome, exe: null, secondi: gi.secondi || 0 };
  const badge = document.getElementById("g-prova");
  badge.hidden = !prova;
  if (prova) badge.textContent = `PROVA TEMA · ${Math.max(0, Math.ceil((prova.fine - Date.now()) / 1000))}s`;
  if (gi.modo !== modoAttuale) {
    modoAttuale = gi.modo;
    document.body.classList.toggle("gioco", modoAttuale === "gioco");
    sessione = { min: null, max: 0, somma: 0, n: 0 };
    if (modoAttuale === "gioco" && !prova) {
      tonoGioco = tonoDa(gi.exe || gi.nome || "");
      document.documentElement.style.setProperty("--h", tonoGioco);
      applicaTema();                          // il colore automatico dipende dal gioco
    } else if (modoAttuale === "gioco") applicaTema();
  }
  if (modoAttuale !== "gioco") return;
  document.getElementById("g-nome").textContent = gi.nome || "GIOCO";
  document.getElementById("g-tempo").textContent = tempoHMS(gi.secondi || 0);
  const v = dati.fps && dati.fps.valore;
  if (v > 0) {
    sessione.min = sessione.min == null ? v : Math.min(sessione.min, v);
    sessione.max = Math.max(sessione.max, v);
    sessione.somma += v; sessione.n += 1;
  }
  document.getElementById("s-min").textContent = sessione.min == null ? "--" : sessione.min;
  document.getElementById("s-max").textContent = sessione.n ? sessione.max : "--";
  document.getElementById("s-med").textContent = sessione.n ? Math.round(sessione.somma / sessione.n) : "--";
}

// ---- aggiornamento principale
function aggiorna(dati) {
  ultimiDati = dati;
  const g = dati.gpu || {};
  g.vram_uso = (g.vram_usata != null && g.vram_totale) ? Math.round(g.vram_usata / g.vram_totale * 100) : null;
  nomiBrevi(dati);

  document.querySelectorAll("[data-v]").forEach(el => {
    const v = prendi(dati, el.dataset.v);
    if (v == null || v === "") { el.textContent = "--"; return; }
    const dec = el.dataset.dec;
    el.textContent = (dec !== undefined && typeof v === "number") ? v.toFixed(+dec) : v;
  });

  document.querySelectorAll("[data-colore]").forEach(el => {
    const t = prendi(dati, el.dataset.v);
    el.className = classeTemp(el.dataset.colore, t);
  });

  document.querySelectorAll("[data-barra]").forEach(el => {
    const v = prendi(dati, el.dataset.barra);
    const tipo = el.dataset.tipoBarra || "uso";
    el.style.width = Math.max(0, Math.min(100, larghezzaBarra(tipo, v))) + "%";
    el.style.background = coloreBarra(tipo, v);
  });

  const n = Math.max(2, impost.grafici.secondi_storico || 120);
  new Set(GRAFICI.map(gr => gr.chiave)).forEach(k => {
    const s = storico[k];
    s.push(prendi(dati, k));
    while (s.length > n) s.shift();
  });
  gestisciGioco(dati);
  GRAFICI.forEach(disegna);

  document.getElementById("fps-app").textContent = (dati.fps && dati.fps.app) || "";
  document.getElementById("avviso").hidden = dati.sensori_ok !== false;
}

// ---- menu del tasto destro
const menu = document.getElementById("menu");
const api = () => (window.pywebview && window.pywebview.api) || null;
let ultimiDati = null;

// il puntatore del mouse si vede solo mentre lo muovi (o con il menu aperto)
let timerMouse = null;
document.addEventListener("mousemove", () => {
  document.body.classList.add("mouse");
  clearTimeout(timerMouse);
  timerMouse = setTimeout(() => { if (menu.hidden) document.body.classList.remove("mouse"); }, 3000);
});

function segnaScelte() {
  menu.querySelectorAll("[data-schermata]").forEach(el =>
    el.classList.toggle("scelta", el.dataset.schermata === schermataScelta));
}

async function apriMenu(x, y) {
  segnaScelte();
  menu.hidden = false;
  document.body.classList.add("mouse");
  const a = api();
  const elenco = document.getElementById("m-monitor");
  if (a) {
    try {
      const st = await a.stato();
      const titolo = menu.querySelector(".m-titolo");
      titolo.textContent = st.nome;
      const ver = document.createElement("small");
      ver.textContent = "v" + st.versione;
      titolo.appendChild(ver);
      elenco.innerHTML = "";
      st.monitor.forEach(m => {
        const v = document.createElement("div");
        v.className = "m-voce" + (m.n === st.monitor_attuale ? " scelta" : "");
        v.textContent = m.testo;
        v.onclick = () => { chiudiMenu(); a.sposta_monitor(m.n); };
        elenco.appendChild(v);
      });
      document.getElementById("m-avvio").classList.toggle("scelta", !!st.avvio_automatico);
      document.getElementById("m-ridotto").classList.toggle("scelta", !!st.ridotto_a_icona);
      const ng = document.getElementById("m-nongioco");      // solo con la schermata gioco
      ng.hidden = !st.gioco_attuale;
      if (st.gioco_attuale) ng.textContent = `🚫 Non è un gioco: ${st.gioco_attuale.nome}`;
      const agg = document.getElementById("m-aggiorna");   // compare solo se su GitHub c'e' una versione nuova
      agg.hidden = !(st.aggiornamento && st.aggiornamento.disponibile);
      if (!agg.hidden) agg.textContent = `⬆ Aggiorna alla versione ${st.aggiornamento.versione}`;
    } catch (e) { elenco.textContent = ""; }
  }
  // il menu non deve uscire dallo schermo
  const w = menu.offsetWidth, h = menu.offsetHeight;
  menu.style.left = Math.max(4, Math.min(x, innerWidth - w - 4)) + "px";
  menu.style.top = Math.max(4, Math.min(y, innerHeight - h - 4)) + "px";
}
function chiudiMenu() { menu.hidden = true; }

document.addEventListener("contextmenu", ev => { ev.preventDefault(); apriMenu(ev.clientX, ev.clientY); });
document.addEventListener("mousedown", ev => { if (!menu.hidden && !menu.contains(ev.target)) chiudiMenu(); });
document.addEventListener("keydown", ev => { if (ev.key === "Escape") chiudiMenu(); });

menu.querySelectorAll("[data-schermata]").forEach(el => el.onclick = () => {
  schermataScelta = el.dataset.schermata;
  chiudiMenu();
  if (ultimiDati) { gestisciGioco(ultimiDati); GRAFICI.forEach(disegna); }
});
document.getElementById("m-avvio").onclick = async ev => {
  const el = ev.currentTarget, a = api();
  if (!a) return;
  el.classList.add("attesa");
  try { el.classList.toggle("scelta", await a.imposta_avvio(!el.classList.contains("scelta"))); }
  finally { el.classList.remove("attesa"); }
};
document.getElementById("m-ridotto").onclick = async ev => {
  const el = ev.currentTarget, a = api();
  if (a) el.classList.toggle("scelta", await a.imposta_ridotto(!el.classList.contains("scelta")));
};
document.getElementById("m-nongioco").onclick = async () => {
  chiudiMenu();
  if (!api()) return;
  await api().non_e_un_gioco();
  schermataScelta = "auto";
  if (ultimiDati) { ultimiDati.gioco = { modo: "desktop" }; gestisciGioco(ultimiDati); GRAFICI.forEach(disegna); }
};
document.getElementById("m-aggiorna").onclick = () => { chiudiMenu(); api() && api().installa_aggiornamento(); };
document.getElementById("m-impostazioni").onclick = () => { chiudiMenu(); api() && api().apri_impostazioni(); };
document.getElementById("m-temi").onclick = () => { chiudiMenu(); api() && api().apri_temi(); };
document.getElementById("m-chiudi").onclick = () => { chiudiMenu(); api() && api().chiudi(); };

// se la finestra cambia misura, i grafici si ridisegnano della misura giusta
window.addEventListener("resize", () => { dimensiona(); GRAFICI.forEach(disegna); });
dimensiona();
GRAFICI.forEach(disegna);
