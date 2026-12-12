/**
 * Anicca Aside two-tool intervention policy (`send_message` vs `pass`).
 * Enforces strict silence restraint and multi-language parity (zero Japanese leakage in non-JA locales).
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
};

export function normalizeLocale(locale) {
  const raw = String(locale || "en").trim().toLowerCase().replace("_", "-");
  if (raw.startsWith("ja")) return "ja";
  if (raw.startsWith("es")) return "es";
  if (raw.startsWith("fr")) return "fr";
  return "en";
}

export function decideAsideAction({ dwellSeconds = 0, tabSwitchesPerMin = 0, focusMode = false, locale = "en" }) {
  const lang = normalizeLocale(locale);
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
