// Text: notes and the PC clipboard in one widget, as two tabs, with a bridge both ways:
// a note can go to the PC clipboard, and the clipboard can be saved as a note.
import { css, h, icon, onTap } from '../core/dom.js';
import notes from './notes.js';
import clipboard from './clipboard.js';

css(`
.w-text { display: flex; flex-direction: column; }
.w-text .tx-head { display: flex; align-items: center; gap: 8px; padding: 12px 14px 0; }
.w-text .tx-tabs { display: flex; gap: 4px; padding: 3px; border-radius: 14px; background: var(--surface); }
.w-text .tx-tabs button { min-height: 36px; padding: 0 14px; border: 0; border-radius: 11px; background: transparent; color: var(--text-2);
  font-weight: 600; font-size: 14px; display: inline-flex; align-items: center; gap: 6px; }
.w-text .tx-tabs button svg.i { width: 16px; height: 16px; }
.w-text .tx-tabs button[aria-selected="true"] { background: var(--surface-3); color: var(--text); }
.w-text .tx-bridge { margin-left: auto; min-height: 36px; padding: 0 12px; font-size: 13px; border-radius: 11px; }
.w-text .tx-pane { flex: 1; min-height: 0; }
.w-text .tx-pane[hidden] { display: none; }
/* The panes reuse the notes and clipboard layouts; their own titles are redundant under the tabs. */
.w-text .tx-pane .card-title { display: none; }
.w-text .tx-pane.w-notes .head { min-height: 0; justify-content: flex-end; }
@container card (width < 330px) { .w-text .tx-tabs button span { display: none; } }
`);

export default {
  type: 'text',
  group: 'Info',
  title: 'Notes & clipboard',
  description: 'A scratchpad saved on the PC, and copying text between the PC and this device',
  icon: 'notes',
  sizes: [[4, 3], [4, 2], [3, 2], [5, 4], [6, 2], [6, 3], [8, 2], [8, 4]],
  mount(card, ctx) {
    const notesPane = h('div', { class: 'tx-pane w-notes', role: 'tabpanel' });
    const clipPane = h('div', { class: 'tx-pane w-clipboard', role: 'tabpanel' });
    const tabNotes = h('button', { role: 'tab' }, icon('notes'), h('span', null, 'Notes'));
    const tabClip = h('button', { role: 'tab' }, icon('clipboard'), h('span', null, 'PC clipboard'));
    const bridge = h('button', { class: 'btn tx-bridge' });
    card.append(h('div', { class: 'tx-head' }, h('div', { class: 'tx-tabs', role: 'tablist' }, tabNotes, tabClip), bridge), notesPane, clipPane);

    const n = notes.mount(notesPane, ctx);
    const c = clipboard.mount(clipPane, ctx);
    const ta = notesPane.querySelector('textarea');
    let clip = null;
    ctx.subscribe('clipboard', (v) => { clip = v; if (tab === 'clipboard') paintBridge(); });

    let tab = ctx.item.options?.tab === 'clipboard' ? 'clipboard' : 'notes';
    const paintBridge = () => {
      if (tab === 'notes') {
        bridge.replaceChildren(icon('send'), 'Copy to PC');
        bridge.title = 'Put this note on the PC clipboard';
        bridge.disabled = !ta.value.trim();
      } else {
        bridge.replaceChildren(icon('notes'), 'Save as note');
        bridge.title = 'Add the PC clipboard text to your notes';
        bridge.disabled = !clip?.text;
      }
    };
    const show = (t, save = true) => {
      tab = t;
      tabNotes.setAttribute('aria-selected', String(t === 'notes'));
      tabClip.setAttribute('aria-selected', String(t === 'clipboard'));
      notesPane.hidden = t !== 'notes';
      clipPane.hidden = t !== 'clipboard';
      paintBridge();
      if (save) ctx.saveOptions({ tab: t });
    };
    onTap(tabNotes, () => show('notes'));
    onTap(tabClip, () => show('clipboard'));
    ta.addEventListener('input', paintBridge);

    onTap(bridge, async () => {
      try {
        if (tab === 'notes') {
          await ctx.call('clipboard', 'set', { text: ta.value });
          ctx.toast('The note is on the PC clipboard');
        } else {
          const text = clip?.truncated ? await ctx.call('clipboard', 'get_full') : clip?.text;
          if (!text) return;
          const joined = ta.value.trim() ? `${ta.value.replace(/\s+$/, '')}\n\n${text}` : text;
          ta.value = joined;
          ta.dispatchEvent(new Event('input')); // saves through the notes pane, as if typed
          show('notes');
          ctx.toast('Added to your notes');
        }
      } catch (e) { ctx.toastError(e); }
    });

    show(tab, false);
    return {
      destroy() { n?.destroy?.(); c?.destroy?.(); },
      update(item) { if (item.options?.tab && item.options.tab !== tab) show(item.options.tab, false); },
    };
  },
};
