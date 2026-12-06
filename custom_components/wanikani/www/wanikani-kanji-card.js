/* WaniKani Kanji Card — shows the kanji of the day from the WaniKani integration, with
   "My level" and "Any level" tabs, your lessons, reviews and level progress. */
const CARD_VERSION = "1.0.0";

const DEFAULTS = {
  entity: "sensor.wanikani_my_level_kanji",
  any_entity: "sensor.wanikani_any_level_kanji",
  default_tab: "mine",
  background: "glass",
  show_stats: true,
  show_mnemonic: false,
  load_fonts: true,
};

const FONT_HREF =
  "https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500&family=Inter:wght@400;500;600&family=Zen+Old+Mincho:wght@400;700&display=swap";

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const titleCase = (s) => String(s ?? "").replace(/\b\w/g, (c) => c.toUpperCase());

// Shown in the card picker before the integration is set up.
const SAMPLE = {
  mine: { state: "森", attributes: { meaning: "forest", meanings: ["forest"], onyomi: ["しん"], kunyomi: ["もり"], level: 12, srs_stage: "Guru I" } },
  any: { state: "曜", attributes: { meaning: "weekday", meanings: ["weekday"], onyomi: ["よう"], kunyomi: [], level: 22 } },
};

const STYLE = `
  :host { display: block; }
  ha-card { display: block; color: #EEF1F2; font-family: Inter, system-ui, sans-serif; padding: 20px 22px; height: 100%; box-sizing: border-box; }
  ha-card.glass { background: rgba(15,20,27,.5); backdrop-filter: blur(18px) saturate(1.15); -webkit-backdrop-filter: blur(18px) saturate(1.15);
                  border: 1px solid rgba(255,255,255,.09); border-radius: 26px; box-shadow: none; }
  ha-card.none { background: none; border: none; box-shadow: none; }
  ha-card.theme { color: var(--primary-text-color); }
  ha-card.theme .lbl, ha-card.theme .title, ha-card.theme .also, ha-card.theme .stat { color: var(--secondary-text-color); }
  ha-card.theme .kanji, ha-card.theme .stat b { color: var(--primary-text-color); }
  ha-card.theme .pill, ha-card.theme .tabs { background: var(--secondary-background-color, rgba(0,0,0,.06)); color: var(--primary-text-color); }
  ha-card.theme .tabs button { color: var(--secondary-text-color); }
  ha-card.theme .tabs button[aria-selected="true"] { background: var(--primary-text-color); color: var(--card-background-color, #fff); }
  ha-card.theme .on { background: rgba(70,130,190,.14); color: #2F6A9E; }
  ha-card.theme .kun { background: rgba(60,150,95,.14); color: #2E7A4C; }
  ha-card.theme .mnemonic { color: var(--secondary-text-color); }
  ha-card.theme .square { background: rgba(238,122,68,.05); }
  .head { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
  .title { flex: 1; font-size: 12px; color: #AEB8BE; }
  .title .jp { color: #F2A27A; font-family: 'Zen Old Mincho', serif; margin-right: 4px; }
  .tabs { display: flex; gap: 3px; padding: 3px; border-radius: 12px; background: rgba(255,255,255,.06); }
  .tabs button { all: unset; padding: 5px 12px; border-radius: 9px; font-size: 12.5px; color: #AEB8BE; cursor: pointer; }
  .tabs button[aria-selected="true"] { background: #EEF1F2; color: #141A21; font-weight: 600; }
  .tabs button:focus-visible { outline: 2px solid #F2A27A; outline-offset: 1px; }
  .pane { display: flex; gap: 20px; }
  .left { width: 176px; flex: none; display: flex; flex-direction: column; align-items: center; gap: 12px; }
  .square { position: relative; width: 176px; height: 176px; border-radius: 20px; background: rgba(251,227,211,.06);
            border: 1px solid rgba(238,122,68,.35); display: grid; place-items: center; overflow: hidden;
            text-decoration: none; color: inherit; }
  .square::before { content: ""; position: absolute; left: 50%; top: 10px; bottom: 10px; border-left: 1px dashed rgba(238,122,68,.3); }
  .square::after { content: ""; position: absolute; top: 50%; left: 10px; right: 10px; border-top: 1px dashed rgba(238,122,68,.3); }
  .kanji { position: relative; font: 700 128px/1 'Zen Old Mincho', serif; color: #FBE3D3; }
  .pill { font-size: 12.5px; padding: 4px 12px; border-radius: 99px; background: rgba(255,255,255,.08); color: #DCE2E5; text-align: center; }
  .right { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .meaning { font: 400 30px/1.1 Outfit, Inter, sans-serif; }
  .also { font-size: 12.5px; color: #AEB8BE; }
  .lbl { font-size: 11.5px; color: #AEB8BE; margin-top: 4px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { font: 17px 'Zen Old Mincho', serif; padding: 3px 12px; border-radius: 10px; }
  .on { background: rgba(143,195,232,.14); color: #CFE6F7; }
  .kun { background: rgba(127,211,160,.14); color: #CDEFD9; }
  .empty { font-size: 13px; color: #AEB8BE; }
  .mnemonic { font-size: 12.5px; line-height: 1.45; color: #C9D1D5; margin-top: 4px; }
  .stats { display: flex; gap: 18px; align-items: center; margin-top: 16px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,.08); font-size: 13px; }
  .stat b { font: 500 18px Outfit, Inter, sans-serif; margin-right: 4px; color: #EEF1F2; }
  .stat { color: #AEB8BE; white-space: nowrap; }
  .prog { flex: 1; min-width: 90px; display: flex; flex-direction: column; gap: 5px; }
  .bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,.08); overflow: hidden; position: relative; }
  .bar span { display: block; height: 100%; background: #EE7A44; border-radius: 99px; }
  .bar i { position: absolute; top: 0; bottom: 0; width: 2px; background: rgba(255,255,255,.5); }
  .msg { color: #AEB8BE; font-size: 13px; }
  @media (max-width: 480px) {
    .pane { flex-direction: column; align-items: center; }
    .right { width: 100%; }
  }
`;

class WaniKaniKanjiCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("wanikani-kanji-card-editor");
  }

  static getStubConfig(hass) {
    const find = (key) =>
      Object.keys(hass.states).find((id) => id.startsWith("sensor.") && id.endsWith(key) && "meanings" in (hass.states[id].attributes || {}));
    return {
      entity: find("my_level_kanji") || DEFAULTS.entity,
      any_entity: find("any_level_kanji") || DEFAULTS.any_entity,
    };
  }

  setConfig(config) {
    this._config = { ...DEFAULTS, ...(config || {}) };
    this._tab = this._config.default_tab === "any" ? "any" : "mine";
    this._sig = null;
    if (this._config.load_fonts) loadFonts();
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    // Only re-render when something the card shows has changed.
    const sig = this._ids().map((id) => hass.states[id]?.last_updated).join("|");
    if (sig !== this._sig) {
      this._sig = sig;
      this._render();
    }
  }

  getCardSize() {
    return this._config?.show_stats ? 5 : 4;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  // sensor.wanikani_my_level_kanji -> sensor.wanikani_  (lessons, reviews and progress live next to it)
  _prefix() {
    return this._config.entity.replace(/my_level_kanji$/, "");
  }

  _ids() {
    const p = this._prefix();
    return [this._config.entity, this._config.any_entity, `${p}lessons`, `${p}reviews`, `${p}level_progress`];
  }

  _state(id) {
    return this._hass?.states?.[id];
  }

  _render() {
    if (!this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const preview = !this._hass || (!this._state(this._config.entity) && !this._state(this._config.any_entity));
    const mine = preview ? SAMPLE.mine : this._state(this._config.entity);
    const any = preview ? SAMPLE.any : this._state(this._config.any_entity);
    const cur = this._tab === "any" ? any : mine;

    const tab = (key, label) =>
      `<button role="tab" data-tab="${key}" aria-selected="${this._tab === key}">${label}</button>`;

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card class="${esc(this._config.background)}">
        <div class="head">
          <div class="title"><span class="jp" lang="ja">今日の漢字</span>Kanji of the day</div>
          <div class="tabs" role="tablist">${tab("mine", "My level")}${tab("any", "Any level")}</div>
        </div>
        ${cur && cur.state && !["unknown", "unavailable"].includes(cur.state) ? this._pane(cur, this._tab) : `<div class="msg">No kanji yet. Check that the WaniKani integration is set up.</div>`}
        ${this._config.show_stats && !preview ? this._stats() : ""}
      </ha-card>`;

    this.shadowRoot.querySelectorAll(".tabs button").forEach((b) =>
      b.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._tab = b.dataset.tab;
        this._render();
      })
    );
  }

  _pane(st, which) {
    const a = st.attributes || {};
    const chips = (list, cls) =>
      (list || []).length
        ? list.map((r) => `<span class="chip ${cls}" lang="ja">${esc(r)}</span>`).join("")
        : `<span class="empty">–</span>`;
    const others = (a.meanings || []).filter((m) => m.toLowerCase() !== String(a.meaning || "").toLowerCase());
    const pill =
      which === "mine"
        ? `Your level ${esc(a.level)}${a.srs_stage ? ` · ${esc(a.srs_stage)}` : ""}`
        : `WaniKani level ${esc(a.level)}`;
    const square = a.url
      ? `<a class="square" href="${esc(a.url)}" target="_blank" rel="noopener" title="Open on WaniKani">`
      : `<div class="square">`;
    return `
      <div class="pane">
        <div class="left">
          ${square}<span class="kanji" lang="ja">${esc(st.state)}</span>${a.url ? "</a>" : "</div>"}
          <span class="pill">${pill}</span>
        </div>
        <div class="right">
          <div class="meaning">${esc(titleCase(a.meaning))}</div>
          ${others.length ? `<div class="also">Also: ${esc(others.join(", "))}</div>` : ""}
          <div class="lbl">音 On’yomi</div>
          <div class="chips">${chips(a.onyomi, "on")}</div>
          <div class="lbl">訓 Kun’yomi</div>
          <div class="chips">${chips(a.kunyomi, "kun")}</div>
          ${this._config.show_mnemonic && a.meaning_mnemonic ? `<div class="mnemonic">${esc(a.meaning_mnemonic)}</div>` : ""}
        </div>
      </div>`;
  }

  _stats() {
    const p = this._prefix();
    const n = (id) => {
      const s = this._state(id);
      return s && !["unknown", "unavailable"].includes(s.state) ? s : null;
    };
    const lessons = n(`${p}lessons`);
    const reviews = n(`${p}reviews`);
    const prog = n(`${p}level_progress`);
    if (!lessons && !reviews && !prog) return "";
    const pa = prog?.attributes || {};
    const pct = pa.kanji_total ? (pa.kanji_passed / pa.kanji_total) * 100 : 0;
    const mark = pa.kanji_total ? (pa.kanji_needed / pa.kanji_total) * 100 : 90;
    return `
      <div class="stats">
        ${lessons ? `<span class="stat"><b>${esc(lessons.state)}</b>lessons</span>` : ""}
        ${reviews ? `<span class="stat"><b>${esc(reviews.state)}</b>reviews</span>` : ""}
        ${
          prog
            ? `<div class="prog" title="Kanji passed on your level. You level up at ${esc(pa.kanji_needed)}.">
                 <span class="stat">${esc(pa.kanji_passed)} of ${esc(pa.kanji_needed)} kanji to level up</span>
                 <div class="bar"><span style="width:${pct.toFixed(0)}%"></span><i style="left:${mark.toFixed(0)}%"></i></div>
               </div>`
            : ""
        }
      </div>`;
  }
}

function loadFonts() {
  if (document.querySelector(`link[data-wanikani-fonts]`)) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = FONT_HREF;
  link.dataset.wanikaniFonts = "1";
  document.head.appendChild(link);
}

class WaniKaniKanjiCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    else this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) =>
        ({
          entity: "My level kanji sensor",
          any_entity: "Any level kanji sensor",
          default_tab: "Tab shown first",
          background: "Background",
          show_stats: "Show lessons, reviews and level progress",
          show_mnemonic: "Show the meaning mnemonic",
          load_fonts: "Load the kanji and number fonts from Google Fonts",
        })[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this._config = ev.detail.value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "entity", selector: { entity: { domain: "sensor", integration: "wanikani" } } },
      { name: "any_entity", selector: { entity: { domain: "sensor", integration: "wanikani" } } },
      {
        name: "default_tab",
        selector: { select: { mode: "dropdown", options: [{ value: "mine", label: "My level" }, { value: "any", label: "Any level" }] } },
      },
      {
        name: "background",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "glass", label: "Frosted glass" },
              { value: "theme", label: "Theme card" },
              { value: "none", label: "None" },
            ],
          },
        },
      },
      { name: "show_stats", selector: { boolean: {} } },
      { name: "show_mnemonic", selector: { boolean: {} } },
      { name: "load_fonts", selector: { boolean: {} } },
    ];
    this._form.data = { ...DEFAULTS, ...this._config };
  }
}

if (!customElements.get("wanikani-kanji-card")) customElements.define("wanikani-kanji-card", WaniKaniKanjiCard);
if (!customElements.get("wanikani-kanji-card-editor"))
  customElements.define("wanikani-kanji-card-editor", WaniKaniKanjiCardEditor);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "wanikani-kanji-card")) {
  window.customCards.push({
    type: "wanikani-kanji-card",
    name: "WaniKani Kanji",
    description: "Kanji of the day from your level and from any level, with lessons, reviews and level progress.",
    preview: true,
    documentationURL: "https://github.com/DanteWinters/WaniKani-Home-Assistant",
  });
}
console.info(`%c WANIKANI-KANJI-CARD %c ${CARD_VERSION} `, "background:#EE7A44;color:#141A21;font-weight:700", "");
