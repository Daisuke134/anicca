/**
 * Anicca Aside two-tool intervention policy (`send_message` vs `pass`).
 * Enforces strict silence restraint and multi-language parity (zero Japanese leakage in non-JA locales).
 */
const JAPANESE_KANA_RE = /[\u3040-\u309F\u30A0-\u30FF]/;

const MESSAGES = {
  en: {
    doomscroll: "You have been scrolling for a while. Close this tab and take one slow breath?",
    overwhelm: "Too many open threads. Pick just one tiny next step and ignore the rest for 10 minutes.",
  },
  ja: {
    doomscroll: "少しスクロールが続いています。タブを閉じて1回だけ深呼吸しませんか？",
    overwhelm: "情報が増えすぎています。10分だけ「いまやる1つ」に絞ってみましょう。",
  },
  es: {
    doomscroll: "Llevas un rato desplazándote. ¿Cerramos esta pestaña y respiramos profundo?",
    overwhelm: "Demasiadas pestañas abiertas. Elige solo un paso pequeño para los próximos 10 minutos.",
  },
  fr: {
    doomscroll: "Tu fais défiler depuis un moment. On ferme cet onglet pour une respiration lente ?",
    overwhelm: "Trop de choses ouvertes. Choisis une seule petite action pour les 10 prochaines minutes.",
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
    trigger = "doomscroll";
  } else if (tabSwitchesPerMin >= 12) {
    trigger = "overwhelm";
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
