import filterSkillsByBalance from './balanceGuard.js';

/**
 * Executes a set of skill functions respecting the liquid‑balance guard.
 *
 * @param {number} balance - Current liquid balance.
 * @param {Object.<string, Function>} skillMap - Mapping from skill name to async function.
 * @returns {Promise<Object>} Result map of skill name to its execution result (or null if skipped).
 */
export async function runSkillsWithGuard(balance, skillMap) {
  const skillNames = Object.keys(skillMap);
  const allowed = filterSkillsByBalance(balance, skillNames);

  const results = {};
  for (const name of skillNames) {
    if (allowed.includes(name)) {
      try {
        results[name] = await skillMap[name]();
      } catch (err) {
        results[name] = { error: err.message };
      }
    } else {
      results[name] = null; // skipped due to low balance
    }
  }
  return results;
}