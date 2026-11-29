'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { validateProfile } = require('../sim/per-user-sim.js');

const SCHEMA_VERSION = 1;
const SOURCE = 'ai_interview_v1';
const QUESTIONS_PATH = path.join(__dirname, 'questions.json');
const MAX_LIFE_STORY_CHARS = 500;
const INTERVENTION_KINDS = ['affirmation', 'humor', 'practical_step', 'reflection', 'breathing'];
const DESIRED_TO_SIM = {
  confidence: 'confidence',
  focus: 'focus',
  calm: 'calm',
  energy: 'energy',
  self_love: 'confidence',
};
const PAIN_TO_SIM = {
  stress: 'stress',
  anxiety: 'anxiety',
  sleep: 'sleep',
  self_doubt: 'self_doubt',
  procrastination: 'self_doubt',
};

const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;
const PHONE_RE = /(?<!\d)(?:\+\d{1,3}[\s.-]?|\d{1,3}[\s.-])?(?:\(\d{1,4}\)|\d{2,4})(?:[\s.-]?\d{2,4}){1,3}(?!\d)/g;
const ISO_DATE_RE = /^\d{4}[-/]\d{1,2}[-/]\d{1,2}$/;

function loadQuestions() {
  const raw = JSON.parse(fs.readFileSync(QUESTIONS_PATH, 'utf8'));
  const list = Array.isArray(raw) ? raw : raw.questions;
  return list.map(q => ({
    ...q,
    ...(q.options ? { options: [...q.options] } : {}),
    ...(q.follow_up ? { follow_up: { ...q.follow_up, when_option: [...q.follow_up.when_option] } } : {}),
  }));
}

function redactPii(text) {
  return text
    .replace(EMAIL_RE, '[REDACTED_EMAIL]')
    .replace(PHONE_RE, match => {
      if (ISO_DATE_RE.test(match)) return match;
      const digits = match.replace(/\D/g, '');
      return digits.length >= 7 && digits.length <= 15 ? '[REDACTED_PHONE]' : match;
    });
}

function sanitizeText(raw, maxLen) {
  if (typeof raw !== 'string') return '';
  const cleaned = redactPii(raw).replace(/\s+/g, ' ').trim();
  return cleaned.length > maxLen ? cleaned.slice(0, maxLen).trim() : cleaned;
}

function validateChoice(question, raw) {
  if (raw === undefined || raw === null) return null;
  if (typeof raw !== 'string' || !question.options.includes(raw)) {
    throw new Error(`answer_invalid:${question.id}`);
  }
  return raw;
}

function validateMulti(question, raw) {
  if (raw === undefined || raw === null) return [];
  const items = Array.isArray(raw) ? raw : (typeof raw === 'string' ? [raw] : null);
  if (!items) throw new Error(`answer_invalid:${question.id}`);
  const out = [];
  for (const item of items) {
    if (typeof item !== 'string' || !question.options.includes(item)) {
      throw new Error(`answer_invalid:${question.id}`);
    }
    if (!out.includes(item)) out.push(item);
  }
  if (question.axis === 'quiet_hours' && out.includes('none')) return ['none'];
  return out;
}

function extractLifeStory(answers, transcript) {
  if (answers.life_story !== undefined && answers.life_story !== null) {
    if (typeof answers.life_story !== 'string') {
      throw new Error('answer_invalid:life_story');
    }
    return answers.life_story;
  }
  if (!Array.isArray(transcript)) return '';
  const parts = [];
  for (const entry of transcript) {
    if (!entry || typeof entry !== 'object') continue;
    if (entry.question_id === 'life_story' || entry.axis === 'life_story') {
      const text = typeof entry.text === 'string' ? entry.text
        : (typeof entry.answer === 'string' ? entry.answer : '');
      if (text) parts.push(text);
    }
  }
  return parts.join(' ');
}

function buildPersona({ personId = null, answers = {}, transcript = [], now = new Date(), consent, localHour } = {}) {
  if (!answers || typeof answers !== 'object' || Array.isArray(answers)) {
    throw new Error('answers_invalid');
  }
  const timestamp = now instanceof Date ? now : new Date(now);
  if (Number.isNaN(timestamp.getTime())) {
    throw new Error('now_invalid');
  }

  const byAxis = new Map(loadQuestions().map(q => [q.axis, q]));
  const answerFor = (axis, alias) => (answers[axis] !== undefined ? answers[axis] : (alias ? answers[alias] : undefined));

  const desiredState = validateChoice(byAxis.get('desired_state'), answerFor('desired_state'));
  const painPoints = validateMulti(byAxis.get('pain_point'), answerFor('pain_point', 'pain_points'));
  const struggleFrequency = validateChoice(byAxis.get('struggle_frequency'), answerFor('struggle_frequency'));
  const stressTrigger = validateChoice(byAxis.get('stress_trigger'), answerFor('stress_trigger'));
  const supportStyle = validateMulti(byAxis.get('support_style'), answerFor('support_style'));
  const humorPreference = validateChoice(byAxis.get('humor_preference'), answerFor('humor_preference'));
  const tone = validateChoice(byAxis.get('tone'), answerFor('tone'));
  const routineAnchor = validateChoice(byAxis.get('routine_anchor'), answerFor('routine_anchor'));
  const quietHours = validateMulti(byAxis.get('quiet_hours'), answerFor('quiet_hours'));

  let hardMoment = null;
  if (answers.hard_moment !== undefined && answers.hard_moment !== null) {
    if (typeof answers.hard_moment !== 'string') throw new Error('answer_invalid:hard_moment');
    const cleaned = sanitizeText(answers.hard_moment, 200);
    hardMoment = cleaned || null;
  }

  const rawLocalHour = answers.local_hour !== undefined ? answers.local_hour : localHour;
  let resolvedLocalHour = null;
  if (rawLocalHour !== undefined && rawLocalHour !== null) {
    if (!Number.isInteger(rawLocalHour) || rawLocalHour < 0 || rawLocalHour > 23) {
      throw new Error('answer_invalid:local_hour');
    }
    resolvedLocalHour = rawLocalHour;
  }

  const lifeStorySummary = sanitizeText(extractLifeStory(answers, transcript), MAX_LIFE_STORY_CHARS);

  const rawConsent = consent !== undefined ? consent : answers.consent;
  const normalizedConsent = {
    simulation: rawConsent?.simulation === true,
    research_data: rawConsent?.research_data === true,
  };

  return {
    schema_version: SCHEMA_VERSION,
    person_id: typeof personId === 'string' && personId.length > 0 ? personId : null,
    created_at: timestamp.toISOString(),
    attributes: {
      desired_state: desiredState,
      pain_points: painPoints,
      struggle_frequency: struggleFrequency,
    },
    trigger_context: {
      hard_moment: hardMoment,
      stress_trigger: stressTrigger,
    },
    receptivity: {
      routine_anchor: routineAnchor,
      quiet_hours: quietHours,
      local_hour: resolvedLocalHour,
    },
    preferences: {
      tone,
      support_style: supportStyle,
      humor_preference: humorPreference,
    },
    life_story_summary: lifeStorySummary,
    consent: normalizedConsent,
    source: SOURCE,
  };
}

function toSimProfile(persona) {
  const attrs = persona?.attributes || {};
  const primaryPain = Array.isArray(attrs.pain_points) ? attrs.pain_points[0] : undefined;
  const candidate = {
    desired_state: DESIRED_TO_SIM[attrs.desired_state],
    pain_point: PAIN_TO_SIM[primaryPain],
    struggle_frequency: attrs.struggle_frequency,
    local_hour: persona?.receptivity?.local_hour ?? null,
  };
  const validated = validateProfile(candidate);
  if (validated.error) {
    throw new Error(`sim_profile_invalid:${validated.error}`);
  }
  return validated.profile;
}

function interventionKinds(persona) {
  const prefs = persona?.preferences || {};
  // Humor only on explicit opt-in (gentle/playful); unknown or 'none' never gets jokes.
  const allowHumor = prefs.humor_preference === 'gentle' || prefs.humor_preference === 'playful';
  const styles = Array.isArray(prefs.support_style) ? prefs.support_style : [];
  const ordered = [];
  const add = kind => {
    if (!INTERVENTION_KINDS.includes(kind)) return;
    if (kind === 'humor' && !allowHumor) return;
    if (!ordered.includes(kind)) ordered.push(kind);
  };
  for (const style of styles) add(style);
  if (allowHumor) add('humor');
  for (const kind of INTERVENTION_KINDS) add(kind);
  return ordered;
}

module.exports = {
  SCHEMA_VERSION,
  loadQuestions,
  buildPersona,
  toSimProfile,
  interventionKinds,
};
