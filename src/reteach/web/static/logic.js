// Pure helpers: no DOM, so they can be tested in Node.

export const EXPLAINED = "explained";

export const COVERAGE_META = {
  explained: { icon: "✔", text: "Explained", tone: "ok" },
  read_not_taught: { icon: "◐", text: "Read, not taught", tone: "warn" },
  caption_only: { icon: "▤", text: "Caption only", tone: "warn" },
  not_in_any_claim: { icon: "∅", text: "Not part of any step", tone: "warn" },
  refused: { icon: "⊘", text: "Could not be read", tone: "bad" },
  failed: { icon: "✖", text: "Failed", tone: "bad" },
};

export function coverageMeta(status) {
  return COVERAGE_META[status] || { icon: "?", text: String(status), tone: "warn" };
}

/** Every panel listed in figures[].panels, with its coverage entry (or a "missing" marker). */
export function coverageSummary(result) {
  const byPanel = new Map();
  for (const c of (result.walkthrough && result.walkthrough.coverage) || []) byPanel.set(c.panel_id, c);
  const groups = [];
  let total = 0;
  let explained = 0;
  for (const fig of result.figures || []) {
    const rows = [];
    for (const p of fig.panels || []) {
      const entry = byPanel.get(p.id);
      const status = entry ? entry.status : "unaccounted";
      total += 1;
      if (status === EXPLAINED) explained += 1;
      rows.push({ panel: p, status, step: entry ? entry.step : null, reason: entry ? entry.reason || "" : "No coverage entry was returned for this panel." });
    }
    groups.push({ key: fig.key, label: fig.label, rows });
  }
  return { groups, total, explained };
}

/** Find a verbatim quote inside span text. Returns [start, end] or null. Tolerates whitespace differences. */
export function findQuote(text, quote) {
  if (!text || !quote) return null;
  const i = text.indexOf(quote);
  if (i >= 0) return [i, i + quote.length];
  const words = quote.trim().split(/\s+/).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length || !words[0]) return null;
  const m = new RegExp(words.join("\\s+")).exec(text);
  return m ? [m.index, m.index + m[0].length] : null;
}

/** Only https links are ever rendered as links. */
export function safeDoiUrl(doi) {
  if (!doi || typeof doi !== "string") return null;
  const d = doi.trim();
  if (/^https:\/\//i.test(d)) return d;
  if (/^[a-z][a-z0-9+.-]*:/i.test(d)) return null;
  const bare = d.replace(/^doi:\s*/i, "");
  return /^10\.\d{4,9}\/\S+$/.test(bare) ? "https://doi.org/" + bare : null;
}

/** Absolute rect (PDF points) of a panel box (fractions of the region). */
export function panelRect(region, box) {
  const [x0, y0, x1, y1] = region.rect;
  const w = x1 - x0;
  const h = y1 - y0;
  return [x0 + box[0] * w, y0 + box[1] * h, x0 + box[2] * w, y0 + box[3] * h];
}

export function statusLabel(item) {
  const q = item.queue_position;
  switch (item.status) {
    case "queued": return q ? `Waiting, position ${q}` : "Waiting for its turn";
    case "running": {
      const stage = stageName(item.stage);
      return item.total ? `${stage} ${item.done}/${item.total}` : stage;
    }
    case "done": return "Ready";
    case "partial": return "Ready, with gaps";
    case "blocked": return "Blocked";
    case "failed": return "Failed";
    case "needs_upload": return "Needs your PDF again";
    default: return String(item.status || "");
  }
}

export function stageName(stage) {
  const map = { reading: "Reading the paper", panels: "Reading panels", figures: "Reading panels", analysis: "Building the argument", teaching: "Writing the walkthrough", queued: "Waiting" };
  if (!stage) return "Working";
  return map[stage] || stage.charAt(0).toUpperCase() + stage.slice(1).replace(/_/g, " ");
}

export function isUnfinished(item) {
  return item.status === "queued" || item.status === "running" || item.status === "needs_upload";
}
