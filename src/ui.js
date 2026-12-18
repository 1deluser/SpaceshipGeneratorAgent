import { SECTIONS, CONTROL_MAP, PRESETS, defaultParams } from './params.js';

const el = (tag, cls, html) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (html != null) n.innerHTML = html;
  return n;
};

const fmt = (c, v) => {
  if (c.type === 'seed') return String(Math.round(v));
  if (c.integer) return String(Math.round(v));
  const dec = c.step && c.step >= 1 ? 0 : c.step && c.step >= 0.1 ? 1 : 2;
  return Number(v).toFixed(dec);
};

/** Build the whole control panel + top bar wiring. */
export function buildUI({ params, onChange, onAction }) {
  const panel = document.getElementById('sections');
  const refreshers = [];
  panel.innerHTML = '';

  for (const section of SECTIONS) {
    const sect = el('section', 'sect');
    sect.dataset.section = section.id;

    const head = el('div', 'sect-head');
    head.innerHTML = `
      <span class="ico">${section.icon}</span>
      <span class="sect-titles"><b>${section.title}</b><i>${section.en}</i></span>
      <span class="chev">▾</span>`;
    const tools = el('div', 'sect-tools');
    const diceBtn = el('button', 'mini', '⟳');
    diceBtn.title = 'Szekció randomizálása';
    diceBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      onAction('random-section', section.id);
    });
    const resetBtn = el('button', 'mini', '↺');
    resetBtn.title = 'Szekció visszaállítása';
    resetBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      onAction('reset-section', section.id);
    });
    tools.append(diceBtn, resetBtn);
    head.appendChild(tools);
    head.addEventListener('click', () => sect.classList.toggle('open'));
    sect.appendChild(head);

    const body = el('div', 'sect-body');
    if (section.desc) body.appendChild(el('p', 'sect-desc', section.desc));

    for (const c of section.controls) {
      const row = el('div', 'row');
      const top = el('div', 'row-top');
      const label = el('span', 'lbl');
      label.textContent = c.label;
      if (c.hint) label.title = c.hint;
      const valueBox = el('span', 'val');
      top.append(label, valueBox);
      row.appendChild(top);

      let input;
      if (c.type === 'range') {
        input = el('input', 'slider');
        input.type = 'range';
        input.min = c.min;
        input.max = c.max;
        input.step = c.step;
        input.addEventListener('input', () => {
          const v = Number(input.value);
          valueBox.textContent = fmt(c, v);
          onChange(c.id, v);
        });
        input.addEventListener('dblclick', () => {
          setValue(c, c.def);
          onAction('reset-control', c.id);
        });
        row.appendChild(input);
      } else if (c.type === 'seed') {
        const wrap = el('div', 'seed-wrap');
        input = el('input', 'seed-input');
        input.type = 'number';
        input.min = 0;
        input.max = c.max;
        input.step = 1;
        input.addEventListener('change', () => {
          const v = Math.max(0, Math.min(c.max, Math.round(Number(input.value) || 0)));
          input.value = v;
          onChange(c.id, v);
        });
        const d = el('button', 'mini wide', '⟳');
        d.title = 'Új seed';
        d.addEventListener('click', () => {
          const v = Math.floor(Math.random() * (c.max + 1));
          input.value = v;
          onChange(c.id, v);
        });
        wrap.append(input, d);
        row.appendChild(wrap);
      } else if (c.type === 'select') {
        input = el('select', 'select');
        for (const o of c.options) {
          const opt = el('option');
          opt.value = String(o.value);
          opt.textContent = o.label;
          input.appendChild(opt);
        }
        input.addEventListener('change', () => {
          onChange(c.id, Number(input.value));
        });
        row.appendChild(input);
      } else if (c.type === 'toggle') {
        row.classList.add('row-toggle');
        valueBox.remove();
        const sw = el('label', 'switch');
        input = el('input');
        input.type = 'checkbox';
        const track = el('span', 'track');
        const knob = el('span', 'knob');
        sw.append(input, track, knob);
        input.addEventListener('change', () => onChange(c.id, input.checked));
        row.appendChild(sw);
      } else if (c.type === 'color') {
        valueBox.remove();
        const wrap = el('div', 'color-wrap');
        input = el('input', 'color');
        input.type = 'color';
        const hex = el('input', 'hex');
        hex.type = 'text';
        hex.spellcheck = false;
        input.addEventListener('input', () => {
          hex.value = input.value.toUpperCase();
          onChange(c.id, input.value);
        });
        hex.addEventListener('change', () => {
          let v = hex.value.trim();
          if (!v.startsWith('#')) v = `#${v}`;
          if (/^#[0-9a-fA-F]{6}$/.test(v)) {
            input.value = v;
            onChange(c.id, v.toLowerCase());
          } else {
            hex.value = input.value.toUpperCase();
          }
        });
        wrap.append(input, hex);
        row.appendChild(wrap);
      } else if (c.type === 'text') {
        input = el('input', 'text-input');
        input.type = 'text';
        input.maxLength = 28;
        input.placeholder = 'pl. Aether Interceptor';
        input.addEventListener('input', () => onChange(c.id, input.value));
        row.appendChild(input);
      }

      if (input) input.dataset.control = c.id;
      body.appendChild(row);
      refreshers.push(() => {
        const v = params[c.id];
        if (c.type === 'range') {
          input.value = v;
          valueBox.textContent = fmt(c, v);
        } else if (c.type === 'seed') {
          if (document.activeElement !== input) input.value = Math.round(v);
        } else if (c.type === 'select') {
          input.value = String(v);
        } else if (c.type === 'toggle') {
          input.checked = !!v;
        } else if (c.type === 'color') {
          input.value = v;
          input.previousElementSibling === null;
          const hex = row.querySelector('.hex');
          if (hex && document.activeElement !== hex) hex.value = String(v).toUpperCase();
        } else if (c.type === 'text') {
          if (document.activeElement !== input) input.value = v;
        }
      });
    }
    sect.classList.add('open');
    sect.appendChild(body);
    panel.appendChild(sect);
  }

  function setValue(c, v) {
    const node = panel.querySelector(`[data-control="${c.id}"]`);
    if (!node) return;
    params[c.id] = v;
    if (c.type === 'range') node.value = v;
    else if (c.type === 'seed') node.value = Math.round(v);
    else if (c.type === 'select') node.value = String(v);
    else if (c.type === 'toggle') node.checked = !!v;
    else if (c.type === 'color') {
      node.value = v;
      const hex = node.parentElement.querySelector('.hex');
      if (hex) hex.value = String(v).toUpperCase();
    } else if (c.type === 'text') node.value = v;
    refresh();
  }

  function refresh() {
    for (const fn of refreshers) fn();
  }

  /* ------------------------------------------------------------- top bar --- */
  const presetSel = document.getElementById('preset');
  presetSel.innerHTML = '';
  const custom = el('option');
  custom.value = '';
  custom.textContent = 'Egyéni beállítás';
  presetSel.appendChild(custom);
  for (const p of PRESETS) {
    const o = el('option');
    o.value = p.id;
    o.textContent = p.name;
    presetSel.appendChild(o);
  }
  presetSel.addEventListener('change', () => {
    if (presetSel.value) onAction('preset', presetSel.value);
  });

  const seedInput = document.getElementById('seed');
  const applySeed = () => {
    const v = Math.max(0, Math.min(99999, Math.round(Number(seedInput.value) || 0)));
    seedInput.value = v;
    onChange('hullSeed', v);
  };
  seedInput.addEventListener('change', applySeed);
  document.getElementById('seed-dice').addEventListener('click', () => {
    const v = Math.floor(Math.random() * 99999);
    seedInput.value = v;
    onChange('hullSeed', v);
  });

  const nameInput = document.getElementById('ship-name');
  nameInput.addEventListener('input', () => onChange('shipName', nameInput.value));
  document.getElementById('name-dice').addEventListener('click', () => onAction('rename'));

  document.getElementById('btn-random').addEventListener('click', () => onAction('randomize'));
  document.getElementById('btn-share').addEventListener('click', () => onAction('share'));
  document.getElementById('btn-export').addEventListener('click', (e) => {
    e.stopPropagation();
    document.getElementById('export-menu').classList.toggle('open');
  });
  document.addEventListener('click', () => document.getElementById('export-menu').classList.remove('open'));
  for (const btn of document.querySelectorAll('#export-menu button')) {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      document.getElementById('export-menu').classList.remove('open');
      onAction('export', btn.dataset.format);
    });
  }

  const toggleView = (id, key) => {
    const b = document.getElementById(id);
    b.addEventListener('click', () => onAction('view', key));
  };
  toggleView('tg-rotate', 'autoRotate');
  toggleView('tg-grid', 'grid');
  toggleView('tg-wire', 'wireframe');
  toggleView('tg-fx', 'fx');

  const quality = document.getElementById('quality');
  quality.addEventListener('change', () => onAction('quality', quality.value));

  document.getElementById('btn-shot').addEventListener('click', () => onAction('export', 'png'));
  document.getElementById('btn-frame').addEventListener('click', () => onAction('frame'));
  const sidebarToggle = document.getElementById('sidebar-toggle');
  sidebarToggle.addEventListener('click', () => document.body.classList.toggle('panel-open'));

  /* --------------------------------------------------------------- state --- */
  function syncTop() {
    seedInput.value = Math.round(params.hullSeed);
    if (document.activeElement !== nameInput) nameInput.value = params.shipName || '';
    document.getElementById('ship-title').textContent = params.shipName || 'Névtelen hajó';
  }

  function syncView(settings) {
    for (const [id, key] of [['tg-rotate', 'autoRotate'], ['tg-grid', 'grid'], ['tg-wire', 'wireframe'], ['tg-fx', 'fx']]) {
      document.getElementById(id).classList.toggle('on', !!settings[key]);
    }
    quality.value = settings.quality;
  }

  function syncAll() {
    refresh();
    syncTop();
  }

  return { refresh, syncTop, syncAll, syncView, setValue, defaultParams };
}

export const __test = { fmt };
