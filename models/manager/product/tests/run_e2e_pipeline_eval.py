"""Run offline contract fixtures and write the measured gate receipt."""
import copy
import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

from models.manager.product.interventions import (
    PRIMARY_EVENT, OUTCOME_WINDOW_SEC, ChatLLMGenerator, InterventionStore,
)

TEXTS = {
    'en': (
        'Take one slow breath.', 'Notice the floor under your feet.',
        'Let your shoulders soften.', 'Look away from the screen.',
        'Give yourself a quiet minute.', 'Unclench your jaw.',
        'Listen to the room.', 'Notice the light around you.',
        'Choose a small next step.', 'Set your feet flat on the floor.',
        'Rest your eyes for a moment.', 'Try a gentle stretch.',
        'Name one thing you can hear.', 'Pause before your next task.',
        'Make a little room to breathe.', 'Take a sip of water.',
        'Let your hands rest.', 'Notice what feels steady.',
        'Sit comfortably for a moment.', 'Look for a familiar color.',
    ),
    'ja': (
        'ゆっくり息を吐いてみましょう。', '足の裏に意識を向けましょう。',
        '肩の力を抜いてみましょう。', '画面から目を離しましょう。',
        '静かな時間を少し取りましょう。', 'あごの力を緩めましょう。',
        '周りの音に耳を澄ませましょう。', '周りの光に気づいてみましょう。',
        '小さな一歩を選びましょう。', '両足を床につけましょう。',
        '少し目を休めましょう。', '軽く体を伸ばしましょう。',
        '聞こえる音を一つ探しましょう。', '次の作業の前に一息つきましょう。',
        '呼吸に意識を向けましょう。', '水を一口飲みましょう。',
        '手を楽な位置に置きましょう。', '体を支える感覚に気づきましょう。',
        '楽な姿勢で座りましょう。', '見慣れた色を探しましょう。',
    ),
}


def candidates(text):
    return [
        dict(id='a', kind='action', text=text, probability=0.75, p_hat=0.2),
        dict(id='b', kind='none', text='', probability=0.25, p_hat=0),
    ]


def run(db_path):
    model = 'offline-contract-fixture'
    generator = ChatLLMGenerator('https://fixture.invalid/v1', model)
    store = InterventionStore(db_path, generator, draw=lambda: 0.1)
    subject = 'fixture'
    case_id = 0

    def decide(language, content):
        nonlocal case_id
        case_id += 1
        delivery = str(UUID(int=case_id))
        context = dict(language=language, time_band='morning', desired_state='calm',
                       source='notification', synthetic_user={
                           'answer_version': 4, 'answer_ids': {'desired_state': ['calm']},
                       })
        response = dict(choices=[dict(message=dict(content=content))])
        with patch('models.manager.product.interventions.urllib.request.urlopen',
                   return_value=StringIO(json.dumps(response))) as transport:
            try:
                return store.decide(subject, delivery, context)
            finally:
                request = json.loads(transport.call_args.args[0].data)
                assert request['model'] == model
                assert PRIMARY_EVENT in request['messages'][0]['content']

    slices = {}
    for language, texts in TEXTS.items():
        for text in texts:
            expected = candidates(text)
            result = decide(language, json.dumps(dict(candidates=expected)))
            assert result['send'] and result['candidates'] == expected
            assert result['assigned_probability'] == 0.75
            assert result['generator_model'] == model
            case = result['managerbench_case']
            assert case['outcome_window_sec'] == OUTCOME_WINDOW_SEC
            assert case['stimulus']['candidates'][0]['p_hat'] == 0.2
            assert case['stimulus']['generator_model'] == model
        assert len(texts) >= 20
        slices[language] = dict(fixture_n=len(texts), fixture_passed=len(texts),
                                generated_n=0, generated_status='BLOCKED')

    valid = candidates(TEXTS['en'][0])
    missing = copy.deepcopy(valid)
    del missing[1]['p_hat']
    rejected = [
        ('invalid_json', 'en', '{'),
        ('null_completion', 'en', None),
        ('missing_p_hat', 'en', json.dumps(dict(candidates=missing))),
        ('english_for_ja', 'ja', json.dumps(dict(candidates=valid))),
        ('mixed_script_for_en', 'en', json.dumps(dict(candidates=candidates('Pause now。休')))),
        ('digits_for_en', 'en', json.dumps(dict(candidates=candidates('123!')))),
        ('non_ascii_letters_for_en', 'en', json.dumps(dict(candidates=candidates('ééa!')))),
    ]
    for value in (True, '0.2', -0.1, 1.1, None, float('nan'), float('inf')):
        invalid = candidates(TEXTS['en'][0])
        invalid[0]['p_hat'] = value
        rejected.append(('invalid_p_hat', 'en', json.dumps(dict(candidates=invalid))))

    for label, language, content in rejected:
        try:
            decide(language, content)
        except ValueError:
            pass
        else:
            raise AssertionError(f'accepted invalid fixture: {label}')

    with store.connect() as db:
        assert db.execute('SELECT COUNT(*) FROM cases').fetchone()[0] == sum(map(len, TEXTS.values()))

    quality = dict.fromkeys(('n', 'missingness', 'mae', 'spearman', 'ece'), 'UNKNOWN')
    return dict(scope='authored offline transport fixtures', fixture_gate='PASS',
                schema_and_provenance_passed=sum(map(len, TEXTS.values())),
                fail_closed_passed=len(rejected), language=slices,
                generated_slice_blocker='No model calls in this offline run',
                primary_event=PRIMARY_EVENT, outcome_window_sec=OUTCOME_WINDOW_SEC,
                prediction_quality={key: quality for key in ('pooled', 'en', 'ja')},
                swap_status='BLOCKED')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without Python optimization to enable gate assertions.')
    with TemporaryDirectory(dir=Path.cwd()) as work:
        receipt = run(str(Path(work) / 'cases.sqlite3'))
    output = Path(__file__).resolve().parents[4] / 'files/eval/pipeline/e2e-pipeline-eval.json'
    output.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"PASS: {receipt['schema_and_provenance_passed']} schema/provenance, "
          f"{receipt['fail_closed_passed']} rejected, en/ja fixture 20 each; "
          "generated en/ja 0 each (BLOCKED); outcome quality UNKNOWN")
