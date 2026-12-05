// Top processes: what's using the PC, grouped by app like Task Manager. Opened by tapping
// CPU or Memory in the system monitor. Tap an app for End task (asks first); Windows' own
// core processes and PadDock are protected.
import { css, fmtBytes, h, icon, onTap } from '../core/dom.js';
import { confirmDialog, sheet, toast, toastError } from '../core/ui.js';

css(`
.procs .seg { display: flex; gap: 4px; padding: 3px; border-radius: 14px; background: var(--surface); align-self: flex-start; }
.procs .seg button { min-height: 36px; padding: 0 16px; border: 0; border-radius: 11px; background: transparent; color: var(--text-2); font-weight: 600; }
.procs .seg button[aria-pressed="true"] { background: var(--surface-3); color: var(--text); }
.procs .pr { display: grid; grid-template-columns: 32px minmax(0, 1fr) auto auto; gap: 2px 12px; align-items: center; padding: 8px 12px;
  border: 0; background: none; width: 100%; text-align: left; color: var(--text); }
.procs .pr .ico { width: 32px; height: 32px; display: grid; place-items: center; grid-row: span 2; }
.procs .pr .ico img { width: 28px; height: 28px; object-fit: contain; }
.procs .pr .ico svg.i { width: 22px; height: 22px; color: var(--text-3); }
.procs .pr .nm { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.procs .pr .nm small { font-weight: 400; color: var(--text-3); }
.procs .pr .v { font-variant-numeric: tabular-nums; text-align: right; white-space: nowrap; min-width: 64px; color: var(--text-2); font-size: 14px; }
.procs .pr .v.on { color: var(--text); font-weight: 600; }
.procs .pr .bar { grid-column: 2 / -1; height: 4px; border-radius: 2px; background: var(--surface-2); overflow: hidden; }
.procs .pr .bar i { display: block; height: 100%; background: var(--accent); transition: width 500ms var(--ease); }
.procs .pr-act { display: none; align-items: center; gap: 10px; padding: 0 12px 12px 56px; font-size: 14px; color: var(--text-3); flex-wrap: wrap; }
.procs .open .pr-act { display: flex; }
`);

const iconCache = new Map();
function procIcon(token, key) {
  if (!iconCache.has(key)) {
    iconCache.set(key, fetch(`/api/processes/icon/${encodeURIComponent(key)}`, { headers: { authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.blob() : null)).then((b) => (b ? URL.createObjectURL(b) : null)).catch(() => null));
  }
  return iconCache.get(key);
}

/** Open the top-processes popup, sorted by "cpu" or "mem". */
export function openProcesses(conn, { sort = 'cpu' } = {}) {
  let unsub = null;
  sheet('What’s using the PC', (body) => {
    const segCpu = h('button', { 'aria-pressed': 'true' }, 'CPU');
    const segMem = h('button', { 'aria-pressed': 'false' }, 'Memory');
    const list = h('div', { class: 'list' }, h('div', { class: 'list-row muted' }, 'Measuring…'));
    const wrap = h('div', { class: 'procs', style: { display: 'flex', flexDirection: 'column', gap: '12px' } },
      h('div', { class: 'seg', role: 'group', 'aria-label': 'Sort by' }, segCpu, segMem), list,
      h('small', { class: 'muted' }, 'Grouped by app. Tap an app to end it; Windows’ own processes are protected.'));
    body.append(wrap);

    let data = null, open = null;
    const rows = new Map(); // key -> {el, ...}
    const setSort = (s) => { sort = s; segCpu.setAttribute('aria-pressed', String(s === 'cpu')); segMem.setAttribute('aria-pressed', String(s === 'mem')); render(); };
    onTap(segCpu, () => setSort('cpu'));
    onTap(segMem, () => setSort('mem'));

    const makeRow = (g) => {
      const ico = h('span', { class: 'ico' }, icon('app'));
      procIcon(conn.token, g.key).then((u) => u && ico.replaceChildren(h('img', { src: u, alt: '' })));
      const r = { nm: h('div', { class: 'nm' }), cpu: h('span', { class: 'v' }), mem: h('span', { class: 'v' }), fill: h('i'), act: h('div', { class: 'pr-act' }) };
      r.btn = h('button', { class: 'pr' }, ico, r.nm, r.cpu, r.mem, h('div', { class: 'bar' }, r.fill));
      r.el = h('div', null, r.btn, r.act);
      onTap(r.btn, () => { open = open === r.key ? null : r.key; render(); });
      return r;
    };

    function render() {
      if (!data) return;
      const groups = data[sort] || [];
      const max = Math.max(1e-9, ...groups.map((g) => g[sort]));
      const nodes = groups.map((g) => {
        let r = rows.get(g.key);
        if (!r) { r = makeRow(g); rows.set(g.key, r); }
        r.key = g.key;
        r.nm.replaceChildren(g.name, ' ', g.count > 1 ? h('small', null, `(${g.count})`) : '');
        r.cpu.textContent = `${g.cpu.toFixed(1)}%`;
        r.mem.textContent = fmtBytes(g.mem);
        r.cpu.classList.toggle('on', sort === 'cpu');
        r.mem.classList.toggle('on', sort === 'mem');
        r.fill.style.width = `${(g[sort] / max) * 100}%`;
        r.el.classList.toggle('open', open === g.key);
        if (open === g.key) {
          if (g.protected) {
            r.act.replaceChildren(icon('lock'), g.key === 'paddock.exe' ? 'This is PadDock itself.' : 'Part of Windows: it can’t be ended here.');
          } else {
            const end = h('button', { class: 'btn danger' }, 'End task');
            onTap(end, async () => {
              const ok = await confirmDialog({
                title: `End ${g.name}?`,
                message: `${g.count > 1 ? `All ${g.count} of its processes are` : 'It is'} asked to close first. If it's still running after a few seconds, it is ended, and unsaved work may be lost.`,
                confirm: 'End task', danger: true,
              });
              if (!ok) return;
              end.disabled = true;
              try { await conn.call('processes', 'end', { key: g.key }, 15000); toast(`${g.name} ended`); open = null; }
              catch (e) { toastError(e); end.disabled = false; }
            });
            r.act.replaceChildren(end);
          }
        }
        return r.el;
      });
      if (!nodes.length) nodes.push(h('div', { class: 'list-row muted' }, 'Nothing to show.'));
      if (nodes.length !== list.children.length || nodes.some((n, i) => list.children[i] !== n)) list.replaceChildren(...nodes);
    }

    unsub = conn.subscribe('processes', (d) => { data = d; render(); });
    setSort(sort);
  }, { onClose: () => unsub?.() });
}
