// Shared by every page: the theme toggle and the redline renderer.

function syncThemeLabel() {
  const btn = document.getElementById('theme-toggle');
  if (btn) btn.textContent = document.documentElement.dataset.theme === 'dark' ? 'Light' : 'Dark';
}

function toggleTheme() {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('sopatch-theme', next); } catch (e) {}
  syncThemeLabel();
}

function escapeHtml(str) {
  if (typeof str !== 'string') return str;
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

// Word-level diff of the current wording against the suggested wording, as
// HTML: unchanged words as text, removed words in <del>, added words in <ins>.
// Words are compared without their whitespace. Each run of changed words is
// shown as one deletion followed by one insertion, the way an editor marks
// a replacement.
function renderRedline(before, after) {
  before = before || '';
  after = after || '';
  const split = s => s.match(/\S+\s*/g) || [];
  const a = split(before), b = split(after);
  const ka = a.map(t => t.trim()), kb = b.map(t => t.trim());
  const n = a.length, m = b.length;

  // Very long texts would make the table below slow; show them whole instead.
  if (n * m > 400000) {
    return (before ? `<del>${escapeHtml(before.trim())}</del> ` : '') + `<ins>${escapeHtml(after.trim())}</ins>`;
  }

  // Longest common subsequence of words, filled from the end.
  const lcs = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      lcs[i][j] = ka[i] === kb[j] ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1]);
    }
  }

  // Walk the table into segments: runs of unchanged words, and hunks of
  // removed and added words between them.
  const segs = [];
  const hunk = () => {
    const last = segs[segs.length - 1];
    if (last && last.op === 'chg') return last;
    const h = { op: 'chg', del: [], ins: [] };
    segs.push(h);
    return h;
  };
  let i = 0, j = 0;
  while (i < n || j < m) {
    if (i < n && j < m && ka[i] === kb[j]) {
      const last = segs[segs.length - 1];
      if (last && last.op === 'eq') { last.a.push(a[i]); last.b.push(b[j]); }
      else segs.push({ op: 'eq', a: [a[i]], b: [b[j]] });
      i++; j++;
    } else if (j >= m || (i < n && lcs[i + 1][j] >= lcs[i][j + 1])) {
      hunk().del.push(a[i++]);
    } else {
      hunk().ins.push(b[j++]);
    }
  }

  // A word or two left unchanged between two edits ("the", "a") makes the
  // markup hard to read, so fold it into one larger edit.
  for (let k = 1; k < segs.length - 1; k++) {
    const [prev, mid, next] = [segs[k - 1], segs[k], segs[k + 1]];
    if (mid.op !== 'eq' || prev.op !== 'chg' || next.op !== 'chg' || mid.a.length > 2) continue;
    const changed = prev.del.length + prev.ins.length + next.del.length + next.ins.length;
    if (changed < 4 * mid.a.length) continue;
    segs.splice(k - 1, 3, {
      op: 'chg',
      del: [...prev.del, ...mid.a, ...next.del],
      ins: [...prev.ins, ...mid.b, ...next.ins]
    });
    k = Math.max(0, k - 2);
  }

  let out = '';
  for (const seg of segs) {
    if (seg.op === 'eq') {
      out += escapeHtml(seg.b.join(''));  // the new text's spacing and line breaks
      continue;
    }
    const del = seg.del.join(''), ins = seg.ins.join('');
    if (out && !/\s$/.test(out)) out += ' ';
    const parts = [];
    if (del.trim()) parts.push(`<del>${escapeHtml(del.trim())}</del>`);
    if (ins.trim()) parts.push(`<ins>${escapeHtml(ins.trim())}</ins>`);
    out += parts.join(' ') + escapeHtml((ins || del).match(/\s*$/)[0]);
  }
  return out.trimEnd();
}

// Server-rendered pages mark redlines with data-before / data-after.
function renderStaticRedlines() {
  document.querySelectorAll('.redline[data-after]').forEach(el => {
    el.innerHTML = renderRedline(el.dataset.before, el.dataset.after);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  syncThemeLabel();
  renderStaticRedlines();
});
