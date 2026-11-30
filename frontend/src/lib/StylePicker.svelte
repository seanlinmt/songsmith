<script>
  let { presets = [], saved = [], activeKeys = new Set(), onToggle, onClose } = $props();

  let query = $state('');
  const FAMILY_STORAGE_KEY = 'songsmith.styleFamily';

  function loadFamily() {
    try {
      const v = localStorage.getItem(FAMILY_STORAGE_KEY);
      return v || 'All';
    } catch {
      return 'All';
    }
  }

  let family = $state(loadFamily());
  let searchEl = $state();
  let panelEl = $state();
  let doneEl = $state();

  $effect(() => {
    try {
      localStorage.setItem(FAMILY_STORAGE_KEY, family);
    } catch {
      /* storage unavailable (private mode) — non-fatal */
    }
  });

  const FAMILIES = [
    { name: 'Hip Hop & Rap', match: ['hip hop', 'boom bap', 'rap', 'trap', 'drill', 'phonk', 'cloud rap'] },
    { name: 'Pop', match: ['pop', 'synth-pop', 'k-pop', 'hyperpop', 'dance pop', 'dream pop', 'city pop'] },
    { name: 'Rock & Metal', match: ['rock', 'metal', 'punk', 'shoegaze', 'grunge', 'post-rock', 'screamo'] },
    { name: 'R&B & Soul', match: ['r&b', 'soul', 'funk', 'gospel', 'motown', 'neo-soul'] },
    { name: 'Electronic', match: ['electronic', 'house', 'techno', 'trance', 'drum & bass', 'dubstep', 'ambient', 'idm', 'synthwave', 'downtempo', 'hardstyle', 'psytrance', 'garage', 'breakbeat'] },
    { name: 'Jazz & Blues', match: ['jazz', 'blues', 'bossa nova', 'swing', 'smooth jazz'] },
    { name: 'Country & Folk', match: ['country', 'folk', 'americana', 'bluegrass', 'acoustic folk'] },
    { name: 'Latin & World', match: ['latin', 'reggae', 'afrobeats', 'salsa', 'amapiano', 'kwaito', 'celtic', 'dancehall', 'ska', 'reggaeton', 'afropop'] },
    { name: 'Classical & Cinematic', match: ['orchestral', 'piano', 'chamber', 'epic', 'trailer', 'strings'] },
    { name: 'Experimental', match: ['experimental', 'vaporwave', 'chillwave', 'industrial', 'trip hop', 'idm', 'noise'] },
  ];

  const familyOf = (entry) => {
    const hay = [entry.name, ...(entry.tags || [])].join(' ').toLowerCase();
    for (const f of FAMILIES) {
      if (f.match.some((m) => hay.includes(m))) return f.name;
    }
    return 'Other';
  };

  const all = $derived(
    [
      ...presets.map((p) => ({ ...p, kind: 'curated', key: p.key })),
      ...saved.map((s) => ({
        key: 'saved:' + s.id,
        name: s.name,
        tags: s.tags || [],
        prompt: s.prompt || '',
        kind: 'saved',
      })),
    ].map((p) => ({ ...p, family: familyOf(p) })),
  );

  const familyTabs = $derived(['All', ...FAMILIES.map((f) => f.name), 'Other'].filter((f, i, a) => a.indexOf(f) === i));

  const filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    const list = all.filter((p) => {
      if (family !== 'All' && p.family !== family) return false;
      if (!q) return true;
      return [p.name, ...(p.tags || [])].join(' ').toLowerCase().includes(q);
    });
    // Saved styles first — the user created them deliberately.
    return [...list].sort((a, b) => {
      if (a.kind !== b.kind) return a.kind === 'saved' ? -1 : 1;
      return a.name.localeCompare(b.name);
    });
  });

  const selectedCount = $derived(all.filter((p) => activeKeys.has(p.key)).length);

  $effect(() => {
    if (searchEl) searchEl.focus();
  });

  function keydown(e) {
    if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
      return;
    }
    if (e.key === 'Tab' && panelEl) {
      const nodes = [...panelEl.querySelectorAll('button, input, [tabindex]:not([tabindex="-1"])')]
        .filter((n) => !n.disabled && n.offsetParent !== null);
      if (!nodes.length) return;
      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  }
</script>

<div class="modal-root" role="presentation" data-od-id="style-picker">
  <button class="modal-backdrop" type="button" aria-label="Close style browser" onclick={onClose}></button>
  <div class="modal style-picker" role="dialog" aria-modal="true" aria-labelledby="stylePickerTitle"
    tabindex="-1" bind:this={panelEl} onkeydown={keydown} data-od-id="style-picker-panel">
    <button class="btn ghost modal-close" type="button" onclick={onClose} aria-label="Close style browser">×</button>
    <h2 class="modal-title" id="stylePickerTitle">Browse styles</h2>
    <p class="field-hint style-picker-sub">Pick any number of styles. Selections stay pinned as chips on the form.</p>

    <div class="style-picker-controls">
      <label class="visually-hidden" for="styleSearch">Search styles</label>
      <input id="styleSearch" class="input style-picker-search" type="search" placeholder="Search by name or tag…"
        bind:value={query} bind:this={searchEl} data-od-id="style-picker-search" />
      <div class="style-picker-families" role="tablist" aria-label="Genre families">
        {#each familyTabs as f (f)}
          <button class="chip" type="button" role="tab" aria-selected={family === f}
            onclick={() => (family = f)}>{f}</button>
        {/each}
      </div>
    </div>

    <div class="style-picker-results" role="listbox" aria-multiselectable="true" aria-label="Styles">
      {#each filtered as p (p.kind + ':' + p.key)}
        <button class="style-pick" type="button" role="option" aria-selected={activeKeys.has(p.key)}
          onclick={() => onToggle(p, p.key)}
          data-od-id="style-pick">
          <span class="style-pick-name">
            {#if p.kind === 'saved'}<span class="saved-dot" aria-hidden="true"></span>{/if}
            {p.name}
          </span>
          <span class="style-pick-tags">{(p.tags || []).slice(0, 4).join(' · ')}</span>
        </button>
      {/each}
      {#if filtered.length === 0}
        <p class="style-picker-empty">No styles match “{query}”.</p>
      {/if}
    </div>

    <div class="style-picker-foot">
      <span class="field-hint">{selectedCount} selected</span>
      <button class="btn primary" type="button" bind:this={doneEl} onclick={onClose} data-od-id="style-picker-done">Done</button>
    </div>
  </div>
</div>

<style>
  .style-picker {
    display: flex;
    flex-direction: column;
    gap: 14px;
    width: min(880px, 100%);
    max-height: calc(100vh - 48px);
    overflow: hidden;
  }
  .style-picker-sub { margin: -6px 0 0; }
  .style-picker-controls {
    position: sticky;
    top: 0;
    z-index: 2;
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding-bottom: 6px;
    background: var(--surface);
  }
  .style-picker-search { width: 100%; }
  .style-picker-families {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .style-picker-results {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
    gap: 10px;
    overflow-y: auto;
    min-height: 120px;
    padding: 2px;
  }
  .style-pick {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: flex-start;
    padding: 12px;
    text-align: left;
    cursor: pointer;
    background: var(--surface-2);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius);
    transition: background 0.15s ease, border-color 0.15s ease;
  }
  .style-pick:hover { background: var(--surface-3); border-color: var(--text-faint); }
  .style-pick[aria-selected="true"] {
    background: var(--accent);
    border-color: var(--accent);
  }
  .style-pick-name {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font: 700 13px/1.2 var(--font);
    color: var(--text);
  }
  .style-pick[aria-selected="true"] .style-pick-name { color: var(--accent-ink); }
  .style-pick-tags { font: 500 11.5px/1.3 var(--font); color: var(--text-dim); }
  .style-pick[aria-selected="true"] .style-pick-tags { color: var(--accent-ink); opacity: 0.8; }
  .style-picker-empty { color: var(--text-dim); font: 500 13px/1.4 var(--font); padding: 12px 2px; }
  .style-picker-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    border-top: 1px solid var(--border);
    padding-top: 12px;
  }
</style>
