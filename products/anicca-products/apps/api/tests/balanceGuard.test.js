import filterSkillsByBalance from '../src/runtime/balanceGuard.js';

describe('balance guard filtering', () => {
  const allSkills = ['self', 'issue-dev', 'yield', 'earn', 'cook', 'trade'];

  test('balance high (>=5) allows all skills', () => {
    const result = filterSkillsByBalance(10, allSkills);
    expect(result).toEqual(expect.arrayContaining(allSkills));
  });

  test('balance low (<5) disables non‑essential skills', () => {
    const result = filterSkillsByBalance(3, allSkills);
    expect(result).toEqual(expect.arrayContaining(['self', 'issue-dev']));
    expect(result).not.toContain('earn');
    expect(result).not.toContain('cook');
    expect(result).not.toContain('trade');
  });

  test('yield allowed only when balance >1', () => {
    expect(filterSkillsByBalance(0.5, ['yield'])).not.toContain('yield');
    expect(filterSkillsByBalance(1.5, ['yield'])).toContain('yield');
  });
});