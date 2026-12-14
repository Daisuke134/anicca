"""Synthetic fixtures only. Never submit these outcomes to a production journal."""
import json
import pytest
from models.manager.product.decision_records import ingest, summarize
from models.manager.product.export_cases import export_journal_cases
from models.manager.eval.dr_offpolicy import evaluate_policy_promotion
from models.manager.product.tests.test_micro_intervention_loop import _v2_decision, T0


def case(i):
    send = bool(i % 2)
    return _v2_decision('a'*64, 'c'+str(i), is_synthetic=False, assigned_probability=.5,
                        treatment_assigned=send, delivery_id='d' if send else None,
                        chosen_action_id='cand_a' if send else 'no_send')['record']


def check(i, flag):
    return dict(schema_version='v2', event='benefit_check', case_id='c'+str(i),
                observed_at=T0+5, is_synthetic=flag, benefit_score=.8 if i%2 else .2)


def journal(path, rows):
    path.write_text(''.join(json.dumps(dict(row, person_id='p'+str(i)))+'\n' for i,row in rows))


@pytest.mark.parametrize('flag', [True, None, 0, 'false'])
def test_mixed_provenance_keeps_denominators_but_cannot_promote(tmp_path, flag):
    path = tmp_path/'j'
    journal(path, [(i,row) for i in range(100) for row in [case(i), check(i,flag)]])
    rows = export_journal_cases(path, now=T0+3600)['cases']
    assert len(rows)==100 and sum(c['treatment_assigned'] for c in rows)==50
    result=evaluate_policy_promotion(rows)
    assert result['verdict']=='HOLD' and result['n_real_used']==0
    assert all(c['participant_benefit'] is None for c in rows)


def test_replay_cannot_change_a_prediction(tmp_path):
    path=tmp_path/'j'
    for ch in 'ab':
        ingest(path, 'p', dict(record_id=ch*64, record=case(1)))
    assert len(path.read_text().splitlines())==1
    with pytest.raises(ValueError):
        ingest(path, 'p', dict(record_id='c'*64, record=dict(case(1),sim_predictions={'cand_a':1})))
    with pytest.raises(ValueError):
        ingest(path, 'p', dict(record_id='f'*64, record=check(1,None)))


def test_past_conflicts_do_not_overwrite_original_forecasts(tmp_path):
    p=tmp_path/'j'
    journal(p,[(0,case(0)),(0,dict(case(0),sim_predictions={'cand_a':1})),(1,case(1)),(1,case(1))])
    result=export_journal_cases(p)
    assert [r['case_id'] for r in result['cases']]==['c1']
    assert result['counts']['conflicting_decisions']==1


def test_benefit_requires_confirmed_case_and_provenance(tmp_path):
    p=tmp_path/'j'
    journal(p,[(1,case(1)),(1,dict(check(1,True),event='shown')),
               (1,check(1,False)),(1,dict(check(1,True),observed_at=T0+6,benefit_score=0)),
               (1,dict(check(1,False),observed_at=T0+7,benefit_score=.3)),
               (1,dict(check(1,False),event='thumbs_up')),(3,check(3,False))])
    row=export_journal_cases(p,now=T0+3600)['cases'][0]
    assert row['participant_benefit']==.3 and row['proximal_engagement'] is None
    assert summarize(p)['real_outcomes_measured']==1
    assert summarize(p)['real_suffering_reduced_count']==0
    with p.open('a') as f:
        f.write(json.dumps(dict(check(1,True),case_id='another',person_id='p1',event='consent_revoked'))+'\n')
    assert export_journal_cases(p)['cases']==[]
    assert summarize(p)['real_outcomes_measured']==0
