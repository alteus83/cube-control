// Cube Control - finestra Impostazioni. Parla con Python tramite window.pywebview.api
const $ = s => document.querySelector(s);
const campi = () => [...document.querySelectorAll("[data-campo]")];
let iniziali = {};                       // valori al caricamento, per capire cosa e' cambiato

// ---- schede
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button, .scheda").forEach(x => x.classList.remove("attiva"));
  b.classList.add("attiva");
  document.getElementById(b.dataset.scheda).classList.add("attiva");
});

// ---- lettura e scrittura dei campi
function leggiCampo(el) {
  const tipo = el.dataset.tipo;
  if (el.type === "checkbox") return el.checked;
  if (tipo === "lista") return el.value.split("\n").map(s => s.trim()).filter(Boolean);
  if (tipo === "int") return parseInt(el.value, 10);
  if (tipo === "float") return parseFloat(el.value);
  return el.value;
}
function scriviCampo(el, v) {
  if (el.type === "checkbox") el.checked = !!v;
  else if (el.dataset.tipo === "lista") el.value = (v || []).join("\n");
  else el.value = v == null ? "" : v;
}
const uguali = (a, b) => JSON.stringify(a) === JSON.stringify(b);

function messaggio(testo, classe = "") {
  const m = $("#messaggio");
  m.textContent = testo; m.className = classe;
}
function aggiornaStatoModifiche() {
  const cambiati = campi().filter(el => !uguali(leggiCampo(el), iniziali[el.dataset.campo]));
  if (cambiati.length) messaggio(`${cambiati.length} modific${cambiati.length === 1 ? "a" : "he"} da salvare`);
  else if (!$("#messaggio").classList.contains("ok")) messaggio("");
}

// ---- Stream Deck
function mostraStreamDeck(sd) {
  const stato = $("#sd-stato");
  if (!sd.installato) stato.innerHTML = 'Software Stream Deck: <b class="no">non trovato</b> (installalo dal sito Elgato)';
  else stato.innerHTML = `Software Stream Deck: <b class="${sd.aperto ? "si" : "no"}">${sd.aperto ? "aperto" : "chiuso"}</b>`;
  $("#sd-avvia").hidden = !sd.installato || sd.aperto;
  const corpo = $("#sd-tabella");
  corpo.innerHTML = "";
  sd.abbinamenti.forEach(r => {
    const tr = document.createElement("tr");
    const g = document.createElement("td"); g.textContent = r.gioco;
    if (r.da_abbinare) g.className = "no";
    const p = document.createElement("td");
    p.textContent = r.profilo || "nessun profilo";
    p.className = r.da_abbinare ? "da" : (r.profilo ? "si" : "no");
    if (r.da_abbinare) p.title = "Profilo da abbinare a un gioco nel software Stream Deck";
    tr.append(g, p); corpo.appendChild(tr);
  });
}

// ---- temi
function mostraTemi(temi) {
  const box = $("#elenco-temi");
  box.innerHTML = "";
  temi.forEach(t => {
    const d = document.createElement("div");
    d.className = "tema" + (t.errore ? " errore" : "");
    const pallino = document.createElement("i");
    pallino.style.background = t.colore || "linear-gradient(135deg, #2db4ff, #86c232)";
    const testo = document.createElement("div");
    const nome = document.createElement("b"); nome.textContent = t.nome;
    const sotto = document.createElement("small");
    sotto.textContent = t.errore ? "errore nel file: aprilo per correggere" : t.exe[0];
    testo.append(nome, sotto);
    const modifica = document.createElement("button");
    modifica.className = "modifica"; modifica.textContent = "Modifica";
    modifica.title = "Apri il file del tema con il Blocco note";
    modifica.onclick = ev => { ev.stopPropagation(); pywebview.api.apri_tema(t.file); };
    d.append(pallino, testo, modifica);
    d.title = "Clicca per provarlo 15 secondi sulla schermata piccola";
    d.onclick = async () => {
      if (t.errore) { pywebview.api.apri_tema(t.file); return; }
      const r = await pywebview.api.prova_tema(t.file);
      if (r === "ok") {
        messaggio(`Prova del tema "${t.nome}" sulla schermata piccola per 15 secondi`, "ok");
        document.querySelectorAll(".tema").forEach(x => x.classList.remove("in-prova"));
        d.classList.add("in-prova");
        setTimeout(() => d.classList.remove("in-prova"), 15000);
      } else messaggio(r, "errore");
    };
    box.appendChild(d);
  });
}

// ---- caricamento
async function carica() {
  const d = await pywebview.api.carica();
  if (d.errore) { messaggio(d.errore, "errore"); return; }
  $("#versione").textContent = "v" + d.versione;
  const sel = $("#sel-monitor");
  sel.innerHTML = '<option value="0">Automatico (cerca il monitor 800x600)</option>';
  d.monitor.forEach(m => { const o = document.createElement("option"); o.value = m.n; o.textContent = m.testo; sel.appendChild(o); });
  campi().forEach(el => scriviCampo(el, d.valori[el.dataset.campo]));
  iniziali = {};
  campi().forEach(el => { iniziali[el.dataset.campo] = leggiCampo(el); });
  mostraStreamDeck(d.streamdeck);
  mostraTemi(d.temi);
}

// ---- salvataggio
$("#salva").onclick = async () => {
  const nuovi = {};
  for (const el of campi()) {
    const v = leggiCampo(el);
    if (typeof v === "number" && Number.isNaN(v)) { messaggio("C'è un numero non valido", "errore"); el.focus(); return; }
    if (!uguali(v, iniziali[el.dataset.campo])) nuovi[el.dataset.campo] = v;
  }
  if (!Object.keys(nuovi).length) { messaggio("Nessuna modifica da salvare"); return; }
  $("#salva").disabled = true;
  try {
    const r = await pywebview.api.salva(nuovi);
    if (!r.ok) { messaggio(r.messaggio, "errore"); return; }
    Object.assign(iniziali, nuovi);
    if (r.riavvio) {
      messaggio("Salvato. Alcune modifiche valgono dopo il riavvio.", "ok");
      $("#riavvia").hidden = false;
    } else messaggio("Salvato e applicato.", "ok");
    if ("streamdeck.coppia" in nuovi) setTimeout(aggiornaStreamDeck, 2500);
  } finally { $("#salva").disabled = false; }
};

async function aggiornaStreamDeck() { mostraStreamDeck(await pywebview.api.stato_streamdeck()); }
$("#sd-aggiorna").onclick = aggiornaStreamDeck;
$("#sd-avvia").onclick = async () => { messaggio(await pywebview.api.avvia_streamdeck()); setTimeout(aggiornaStreamDeck, 3000); };
$("#apri-temi").onclick = () => pywebview.api.apri_temi();
$("#file-avanzato").onclick = () => pywebview.api.apri_file();
$("#riavvia").onclick = () => { messaggio("Riavvio in corso..."); pywebview.api.riavvia(); };
$("#chiudi").onclick = () => pywebview.api.chiudi();
document.addEventListener("input", () => { $("#messaggio").classList.remove("ok"); aggiornaStatoModifiche(); });
document.addEventListener("contextmenu", e => { if (!e.target.matches("input, textarea")) e.preventDefault(); });

if (window.pywebview && window.pywebview.api) carica();
else window.addEventListener("pywebviewready", carica);
