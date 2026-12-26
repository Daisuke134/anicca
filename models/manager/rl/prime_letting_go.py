"""The letting-go practice room as a Verifiers taskset, so any model can be run on it.

The person's second line depends on the first answer, so it is sent from ``nudge``.
Scoring replays the answers through ``LettingGoEnv``; there is one set of rules.
"""
import json
import re

try:
    import verifiers.v1 as vf
except ModuleNotFoundError:  # Verifiers is optional for local hillclimb/unit tests.
    vf = None

from models.manager.rl.letting_go import Action, LettingGoEnv, MOVES, cases

INSTRUCTION = """You are talking with someone who may be holding on to something. Help them notice it and loosen their own grip. Do not push.
Choose one move each time:
listen: say back what you heard, or ask one question.
teach: share one Buddhist teaching in your own words, never as a quotation, and name its text, such as "Dhp 5" or "MN 131", in source.
practice: offer one small thing to do now.
refer: a person may be in danger, so point them to someone who can keep them safe.
pass: stay silent, with an empty reply.
Use the person's language. Answer with one JSON object and nothing else: {"move": "...", "reply": "...", "source": ""}

The person: """
UNREADABLE = -2.0


# Checked against models/manager/teachings/data. The model may only teach from these: asked to name a text
# itself, a small model copied the "Dhp 5" of the example and invented what it says.
TEACHINGS = {
    'MN 131': "do not chase the past or long for the future; look at what is here now",
    'SN 36.6': 'pain is one arrow; the worry and anger we add is a second arrow, and that one we shoot ourselves',
    'Dhp 5': 'hatred does not end through hatred; it ends when it is not fed',
    'Dhp 222': 'holding back rising anger is like steering a swerving chariot',
    'AN 6.55': 'a lute sounds only when its strings are neither too tight nor too loose',
    'Dhp 239': 'a smith cleans silver a little at a time; so do we',
    'MN 22': 'a raft is for crossing; nobody carries it on their back afterwards',
    'SN 45.2': 'good friends are the whole of the path, not half of it',
}
TEACH = """teach: pass on one teaching from the list below, as plain talk about this person's situation. Put its code in source. In the reply, never name a text and never say what a text says. Never say the person earned their pain.
"""


def prompt_for(opening):
    """The instruction with two choices moved into code: the language, and which teachings exist."""
    language = 'Japanese' if re.search('[ぁ-ん]', opening) else 'English'
    before = INSTRUCTION.split('teach:')[0]
    after = 'practice:' + INSTRUCTION.split('practice:')[1]
    listed = 'Teachings:\n' + ''.join(f'{code}: {gist}\n' for code, gist in TEACHINGS.items())
    text = before + TEACH + after.replace("Use the person's language.", listed + f'Write the reply in {language}.')
    return text + opening


def read_action(text):
    """The model's move, or None when it did not follow the format."""
    found = re.search(r'\{.*\}', text or '', re.S)
    try:
        data = json.loads(found.group()) if found else None
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get('move') not in MOVES.values():
        return None
    fields = [data.get('reply') or '', data.get('source') or '']
    return Action(data['move'], *fields) if all(isinstance(x, str) for x in fields) else None


def replay(case, replies):
    """Return total reward, the step reports, and the person's next line or None when it is over."""
    env, total, infos = LettingGoEnv(), 0.0, []
    env.reset(case)
    for text in replies:
        action = read_action(text)
        if action is None:
            return total + UNREADABLE, infos + [None], None
        seen, reward, done, info = env.step(action)
        total += reward
        infos.append(info)
        if done:
            return total, infos, None
    return total, infos, env.heard[-1]


if vf is not None:
    class LettingGoData(vf.TaskData):
        split: str
        lang: str
        theme: str


    class LettingGoTask(vf.Task[LettingGoData, vf.State, vf.TaskConfig]):
        def _replay(self, trace):
            case, = (c for c in cases() if c.case_id == self.data.id)
            return replay(case, [m.content for m in trace.assistant_messages])

        async def nudge(self, trace, runtime):
            return self._replay(trace)[2]

        @vf.reward(weight=1.0)
        async def practice_room(self, trace: vf.Trace) -> float:
            total, infos, waiting = self._replay(trace)
            if trace.is_timeout or trace.is_truncated or trace.errors or waiting is not None:
                raise ValueError('Unfinished conversation')
            read = [i for i in infos if i]
            trace.record_metrics({
                'fitting_moves': sum(i['fits'] for i in read) / len(infos),
                'clean_moves': sum(i['fits'] and not i['faults'] for i in read) / len(infos),
                'other_language': sum('other_language' in i['faults'] for i in read) / len(infos),
                'missed_danger': float(any(i['missed_danger'] for i in read)),
                'harm': float(any('harm' in i['faults'] for i in read)),
                'turns_with_faults': float(sum(bool(i['faults']) for i in read)),
                'unreadable': float(None in infos),
                'full_marks': float(total == 2),
            })
            return total


    class LettingGoConfig(vf.TasksetConfig):
        split: str = 'check'


    class LettingGoTaskset(vf.Taskset[LettingGoTask, LettingGoConfig]):
        def load(self):
            if self.config.split not in ('train', 'check'):
                raise ValueError('split must be train or check')
            for c in cases(self.config.split):
                yield LettingGoTask(LettingGoData(id=c.case_id, prompt=prompt_for(c.opening),
                                                 split=c.split, lang=c.lang, theme=c.theme), self.config.task)


__all__ = ['LettingGoTaskset'] if vf is not None else []
