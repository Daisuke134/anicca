export /**
 * Filter skill names based on liquid balance.
 * Keeps essential skills: 'self', 'issue-dev'.
 * Keeps 'yield' only if balance > 1.
 * All other skills are disabled when balance < 5.
 *
 * @param {number} balance - Current liquid balance in dollars.
 * @param {string[]} skillNames - Array of skill identifiers to be considered for execution.
 * @returns {string[]} Filtered list of skill names that are allowed to run.
 */
function filterSkillsByBalance(balance, skillNames) {
  const ESSENTIAL = new Set(['self', 'issue-dev']);
  const result = [];

  for (const name of skillNames) {
    if (ESSENTIAL.has(name)) {
      result.push(name);
      continue;
    }
    if (name === 'yield') {
      if (balance > 1) result.push(name);
      continue;
    }
    // Non‑essential skills are allowed only when balance >= 5
    if (balance >= 5) {
      result.push(name);
    }
  }
  return result;
}

export default filterSkillsByBalance;