'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { validateProfile, simulate } = require('../sim/per-user-sim.js');
const {
  SCHEMA_VERSION,
  loadQuestions,
  buildPersona,
  toSimProfile,
  interventionKinds,
} = require('./persona.js');

const ALLOWED_AXES = new Set([
  'desired_state',
  'pain_point',
  'struggle_frequency',
  'hard_moment',
  'stress_trigger',
  'support_style',
  'humor_preference',
  'tone',
  'routine_anchor',
  'quiet_hours',
  'life_story',
]);

test('question ids are unique, capped at 10 core questions, and have EN+JA text', () => {
  const questions = loadQuestions();
  assert.ok(Array.isArray(questions));
  assert.ok(questions.length >= 1 && questions.length <= 10);
  const ids = questions.map(q => q.id);
  assert.equal(new Set(ids).size, ids.length);
  for (const q of questions) {
    assert.ok(ALLOWED_AXES.has(q.axis), `unexpected axis: ${q.axis}`);
    assert.ok(typeof q.text_en === 'string' && q.text_en.length > 0);
    assert.ok(typeof q.text_ja === 'string' && q.text_ja.length > 0);
  }
});

test('every choice/multi question has valid options and free_text has none', () => {
  const questions = loadQuestions();
  const byAxis = new Map(questions.map(q => [q.axis, q]));
  for (const q of questions) {
    if (q.type === 'choice' || q.type === 'multi') {
      assert.ok(Array.isArray(q.options) && q.options.length > 0, `missing options for ${q.id}`);
      assert.equal(new Set(q.options).size, q.options.length, `duplicate options for ${q.id}`);
      if (q.follow_up) {
        assert.ok(Array.isArray(q.follow_up.when_option) && q.follow_up.when_option.length > 0);
        for (const opt of q.follow_up.when_option) {
          assert.ok(q.options.includes(opt), `invalid follow_up option ${opt} on ${q.id}`);
        }
        assert.ok(typeof q.follow_up.text_en === 'string' && q.follow_up.text_en.length > 0);
        assert.ok(typeof q.follow_up.text_ja === 'string' && q.follow_up.text_ja.length > 0);
      }
    } else if (q.type === 'free_text') {
      assert.equal(q.options, undefined, `free_text question ${q.id} should not have options`);
    } else {
      assert.fail(`unexpected question type: ${q.type}`);
    }
  }
  assert.deepEqual(byAxis.get('desired_state').options, ['confidence', 'focus', 'calm', 'energy', 'self_love']);
  assert.deepEqual(byAxis.get('pain_point').options, ['stress', 'anxiety', 'sleep', 'self_doubt', 'procrastination']);
  assert.deepEqual(byAxis.get('struggle_frequency').options, ['rarely', 'weekly', 'daily', 'many_times_daily']);
  assert.deepEqual(byAxis.get('humor_preference').options, ['none', 'gentle', 'playful']);
  assert.deepEqual(byAxis.get('support_style').options, ['affirmation', 'practical_step', 'reflection', 'humor', 'breathing']);
  assert.equal(byAxis.get('life_story').type, 'free_text');
});

test('buildPersona happy path builds a complete synthetic persona', () => {
  const now = new Date('2026-11-29T10:00:00.000Z');
  const persona = buildPersona({
    personId: 'lm_person_42',
    now,
    answers: {
      desired_state: 'calm',
      pain_point: ['anxiety', 'sleep'],
      struggle_frequency: 'daily',
      hard_moment: 'Sunday evening before work',
      stress_trigger: 'night',
      routine_anchor: 'bedtime',
      quiet_hours: ['morning', 'afternoon'],
      local_hour: 21,
      tone: 'gentle',
      support_style: ['breathing', 'affirmation'],
      humor_preference: 'gentle',
      life_story: 'Yesterday my chest felt tight before bed and I could not switch off.',
      consent: { simulation: true, research_data: false },
    },
  });

  assert.equal(SCHEMA_VERSION, 1);
  assert.deepEqual(persona, {
    schema_version: 1,
    person_id: 'lm_person_42',
    created_at: '2026-11-29T10:00:00.000Z',
    attributes: {
      desired_state: 'calm',
      pain_points: ['anxiety', 'sleep'],
      struggle_frequency: 'daily',
    },
    trigger_context: {
      hard_moment: 'Sunday evening before work',
      stress_trigger: 'night',
    },
    receptivity: {
      routine_anchor: 'bedtime',
      quiet_hours: ['morning', 'afternoon'],
      local_hour: 21,
    },
    preferences: {
      tone: 'gentle',
      support_style: ['breathing', 'affirmation'],
      humor_preference: 'gentle',
    },
    life_story_summary: 'Yesterday my chest felt tight before bed and I could not switch off.',
    consent: {
      simulation: true,
      research_data: false,
    },
    source: 'ai_interview_v1',
  });
});

test('invalid option throws answer_invalid:<question_id>', () => {
  assert.throws(
    () => buildPersona({ personId: 'p1', answers: { desired_state: 'wealth' } }),
    /^Error: answer_invalid:desired_state$/
  );
  assert.throws(
    () => buildPersona({ personId: 'p1', answers: { pain_point: ['stress', 'boredom'] } }),
    /^Error: answer_invalid:pain_point$/
  );
  assert.throws(
    () => buildPersona({ personId: 'p1', answers: { humor_preference: 'sarcastic' } }),
    /^Error: answer_invalid:humor_preference$/
  );
  assert.throws(
    () => buildPersona({ personId: 'p1', answers: { local_hour: 25 } }),
    /^Error: answer_invalid:local_hour$/
  );
});

test('PII redaction strips email and phone numbers in life_story and caps at 500 chars', () => {
  const longText = `Rough day after a 30 minute call. Reach me at alice.test+1@example.co.jp or 090-1234-5678 or +1 (555) 234-5678. ${'hard '.repeat(130)}`;
  const persona = buildPersona({
    personId: 'p_pii',
    answers: {
      desired_state: 'calm',
      pain_point: ['stress'],
      struggle_frequency: 'weekly',
      life_story: longText,
    },
  });

  assert.ok(persona.life_story_summary.length <= 500);
  assert.ok(!persona.life_story_summary.includes('alice.test+1@example.co.jp'));
  assert.ok(!persona.life_story_summary.includes('090-1234-5678'));
  assert.ok(!persona.life_story_summary.includes('555'));
  assert.ok(persona.life_story_summary.includes('[REDACTED_EMAIL]'));
  assert.ok(persona.life_story_summary.includes('[REDACTED_PHONE]'));
  assert.ok(persona.life_story_summary.includes('30 minute call'));
});

test('toSimProfile passes validateProfile for all 5x5 desired_state x pain_point combos', () => {
  const desiredStates = ['confidence', 'focus', 'calm', 'energy', 'self_love'];
  const painPoints = ['stress', 'anxiety', 'sleep', 'self_doubt', 'procrastination'];

  for (const desired of desiredStates) {
    for (const pain of painPoints) {
      const persona = buildPersona({
        personId: `p_${desired}_${pain}`,
        answers: {
          desired_state: desired,
          pain_point: [pain, 'stress'],
          struggle_frequency: 'daily',
          local_hour: 9,
        },
      });
      const profile = toSimProfile(persona);
      const checked = validateProfile(profile);
      assert.equal(checked.error, undefined, `failed for ${desired} x ${pain}: ${checked.error}`);
      assert.deepEqual(checked.profile, profile);
      assert.equal(profile.local_hour, 9);
      if (desired === 'self_love') assert.equal(profile.desired_state, 'confidence');
      if (pain === 'procrastination') assert.equal(profile.pain_point, 'self_doubt');
      const simResult = simulate({ personId: persona.person_id, profile });
      assert.ok(simResult.decision.category);
    }
  }
});

test('interventionKinds excludes humor when humor_preference is none and orders support_style first', () => {
  const noHumor = buildPersona({
    personId: 'p_no_humor',
    answers: {
      support_style: ['breathing', 'humor', 'practical_step'],
      humor_preference: 'none',
    },
  });
  const kindsNoHumor = interventionKinds(noHumor);
  assert.ok(!kindsNoHumor.includes('humor'));
  assert.deepEqual(kindsNoHumor, ['breathing', 'practical_step', 'affirmation', 'reflection']);

  const gentleHumor = buildPersona({
    personId: 'p_gentle',
    answers: {
      support_style: ['reflection', 'breathing'],
      humor_preference: 'gentle',
    },
  });
  assert.deepEqual(interventionKinds(gentleHumor), [
    'reflection',
    'breathing',
    'humor',
    'affirmation',
    'practical_step',
  ]);
});

test('consent defaults to false when absent and optional axes default to null or empty array', () => {
  const persona = buildPersona({
    personId: 'p_minimal',
    answers: {
      desired_state: 'focus',
      pain_point: ['procrastination'],
      struggle_frequency: 'rarely',
    },
  });

  assert.deepEqual(persona.consent, { simulation: false, research_data: false });
  assert.equal(persona.trigger_context.hard_moment, null);
  assert.equal(persona.trigger_context.stress_trigger, null);
  assert.equal(persona.receptivity.routine_anchor, null);
  assert.deepEqual(persona.receptivity.quiet_hours, []);
  assert.equal(persona.receptivity.local_hour, null);
  assert.equal(persona.preferences.tone, null);
  assert.deepEqual(persona.preferences.support_style, []);
  assert.equal(persona.preferences.humor_preference, null);
  assert.equal(persona.life_story_summary, '');
});

test('interventionKinds excludes humor when humor_preference is unknown (opt-in only)', () => {
  const persona = buildPersona({ personId: 'u-x', answers: { desired_state: 'calm', pain_point: ['stress'], struggle_frequency: 'daily', support_style: ['humor', 'breathing'] } });
  const kinds = interventionKinds(persona);
  assert.ok(!kinds.includes('humor'));
  assert.equal(kinds[0], 'breathing');
});
