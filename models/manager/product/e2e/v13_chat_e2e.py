"""E2E against the real Manager via the relay, mimicking the v13 app's request shape
(ChatClient/ChatView: guest token, context incl. recent_chat of last 6 turns).
Usage: python v13_chat_e2e.py [BASE]   (BASE default https://anicca-relay.onrender.com/api)
Exit 1 on any failed check; prints every real reply."""
import json, sys, uuid, urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'https://anicca-relay.onrender.com/api').rstrip('/')


def post(path, body, tok=None, timeout=70):
    h = {'Content-Type': 'application/json'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    r = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers=h)
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def guest():
    return post('/auth/guest', {'device_id': str(uuid.uuid4())})['token']


class Session:
    def __init__(self, lang, ctx):
        self.tok, self.lang, self.ctx, self.log = guest(), lang, ctx, []

    def say(self, text):
        recent = ' | '.join(('U: ' if u else 'A: ') + t for u, t in self.log[-6:])[-700:]
        ctx = dict(self.ctx, lang=self.lang, time_zone='Asia/Tokyo' if self.lang == 'ja' else 'America/New_York')
        if recent:
            ctx['recent_chat'] = recent
        reply = post('/manager/chat', {'message': text, 'context': ctx}, self.tok)['reply']
        self.log += [(True, text), (False, reply)]
        print(f'[{self.lang}] U: {text}\n[{self.lang}] A: {reply}\n')
        return reply


def has_ja(s):
    return any('\u3040' <= c <= '\u30ff' or '\u4e00' <= c <= '\u9fff' for c in s)


fails = []


def check(name, ok):
    print(('PASS ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


ja = Session('ja', {'sleep': '5-7時間', 'goal_text': '朝ちゃんと起きたい'})
r = [ja.say('こんにちは'), ja.say('飼っている猫の名前はミケです。朝は猫に起こされます'),
     ja.say('今日は少し眠いです'), ja.say('ところで、私の猫の名前、覚えてる?'),
     ja.say('今朝の目標は何だったっけ?'), ja.say('ありがとう、また明日ね')]
check('6 turns returned non-empty', all(x.strip() for x in r))
check('language kept: all JA replies contain Japanese', all(has_ja(x) for x in r))
check('context carry: recalls cat name from turn 2 at turn 4', 'ミケ' in r[3])
check('context carry: goal (context) mentioned at turn 5', '起き' in r[4])

en = Session('en', {'sleep': '5-7 hours', 'goal_text': 'wake up on time'})
e = [en.say('Hi'), en.say('My dog is called Rex and he wakes me up'), en.say("What's my dog's name?")]
check('language kept: EN replies contain no Japanese', not any(has_ja(x) for x in e))
check('context carry (EN): recalls Rex', 'Rex' in e[2])

hi = {'b5_e1': '5', 'b5_e2': '1', 'b5_n1': '5', 'b5_n2': '1', 'risk': 'coin', 'loss': 'yes'}
lo = {'b5_e1': '1', 'b5_e2': '5', 'b5_n1': '1', 'b5_n2': '5', 'risk': 'sure', 'loss': 'no'}
a = Session('ja', dict(hi, goal_text='朝ちゃんと起きたい')).say('週末、何をして過ごそう?')
b = Session('ja', dict(lo, goal_text='朝ちゃんと起きたい')).say('週末、何をして過ごそう?')
print('twin A(high E/N):', a, '\ntwin B(low E/N):', b)
check('twin answers change the reply (replies differ; weak evidence, not proof of reflection)', a != b)
sys.exit(1 if fails else 0)
