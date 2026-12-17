/**
 * Anicca Aside two-tool intervention policy (`send_message` vs `pass`).
 * Enforces strict silence restraint, user pause control, 6-locale parity
 * (zero Japanese leakage in non-JA locales), and opt-in v2 decision records.
 */
const JAPANESE_KANA_RE = /[\u3040-\u309F\u30A0-\u30FF]/;

export const SWITCH_THRESHOLD = 12;

const MESSAGES = {
  en: {
    long_dwell: "This tab has been active for at least 15 minutes. Take a breath?",
    frequent_switches: "You’ve switched tabs often in the last minute. Want to pick one small task?",
  },
  ja: {
    long_dwell: "このタブを開いたまま15分以上経ちました。一息つきませんか？",
    frequent_switches: "この1分間に何度もタブを切り替えました。やることを1つに絞ってみませんか？",
  },
  es: {
    long_dwell: "Esta pestaña lleva al menos 15 minutos activa. ¿Hacemos una pausa?",
    frequent_switches: "Has cambiado de pestaña muchas veces en el último minuto. ¿Elegimos una sola tarea?",
  },
  fr: {
    long_dwell: "Cet onglet est actif depuis au moins 15 minutes. Une petite pause ?",
    frequent_switches: "Tu as souvent changé d’onglet ces 60 dernières secondes. On choisit une seule tâche ?",
  },
  de: {
    long_dwell: "Dieser Tab ist seit mindestens 15 Minuten aktiv. Kurz durchatmen?",
    frequent_switches: "Du hast in der letzten Minute oft den Tab gewechselt. Eine kleine Aufgabe wählen?",
  },
  pt: {
    long_dwell: "Esta aba está ativa há pelo menos 15 minutos. Vamos fazer uma pausa?",
    frequent_switches: "Você trocou de aba várias vezes no último minuto. Escolhemos uma tarefa pequena?",
  },
};

export function normalizeLocale(locale) {
  const raw = String(locale || "en").trim().toLowerCase().replace("_", "-");
  if (raw.startsWith("ja")) return "ja";
  if (raw.startsWith("es")) return "es";
  if (raw.startsWith("fr")) return "fr";
  if (raw.startsWith("de")) return "de";
  if (raw.startsWith("pt")) return "pt";
  return "en";
}

export function decideAsideAction({
  dwellSeconds = 0,
  tabSwitchesPerMin = 0,
  focusMode = false,
  paused = false,
  locale = "en",
}) {
  const lang = normalizeLocale(locale);
  if (paused) {
    return { tool: "pass", reason: "paused_by_user", locale: lang };
  }
  if (focusMode) {
    return { tool: "pass", reason: "focus_mode_active", locale: lang };
  }
  let trigger = null;
  if (dwellSeconds >= 900) {
    trigger = "long_dwell";
  } else if (tabSwitchesPerMin >= SWITCH_THRESHOLD) {
    trigger = "frequent_switches";
  }
  if (!trigger) {
    return { tool: "pass", reason: "no_friction_detected", locale: lang };
  }
  const content = MESSAGES[lang][trigger];
  if (lang !== "ja" && JAPANESE_KANA_RE.test(content)) {
    return { tool: "pass", reason: "language_guard_blocked", locale: lang };
  }
  return { tool: "send_message", trigger, locale: lang, content };
}

/**
 * Build a shared v2 decision record only when explicit user consent is true.
 * Fail-closed: returns null if consented !== true.
 */
export function createDecisionRecord({
  decision,
  dwellSeconds = 0,
  tabSwitchesPerMin = 0,
  consented = false,
  outcome = null,
  decisionId = null,
  timestamp = new Date().toISOString(),
}) {
  if (consented !== true || !decision || typeof decision !== "object") {
    return null;
  }
  const id = decisionId || `aside-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  return {
    schema_version: "v2",
    surface: "chrome_aside",
    is_synthetic: false,
    decision_id: id,
    timestamp,
    locale: decision.locale ?? "en",
    tool: decision.tool,
    trigger: decision.trigger ?? null,
    reason: decision.reason ?? null,
    dwell_seconds: Math.max(0, Math.round(dwellSeconds)),
    tab_switches_per_min: Math.max(0, Math.round(tabSwitchesPerMin)),
    outcome: outcome === "helpful" || outcome === "dismissed" ? outcome : null,
  };
}
