"""MOCK TEST ground truth; never output measured scientific artifacts."""
import json
from pathlib import Path

import pytest

from experiments.data import audit_and_manifest,load_dataset,select_samples
from experiments.metrics import paired_comparison,score
from experiments.run import ExperimentConfig,execute,read_predictions,run_lock,write_predictions
from smishx.utils import file_hash,fingerprint
from tests.test_lab_pipeline import MockAdapter


def toy(sample,label,pred,status='ok'):
    return {'sample_id':sample,'ground_truth':label,'prediction_subtype':pred,
            'prediction_binary':None if pred is None else 'legitimate' if pred=='legitimate' else 'malicious',
            'status':status,'execution_kind':'mock','latency_ms':10,'metadata':{'llm_calls':2}}


@pytest.mark.mock
def test_denominators_confusion_and_coverage():
    records=[toy('1','legitimate','legitimate'),toy('2','spam','phishing'),toy('3','phishing','legitimate'),
             toy('4','spam',None,'error'),toy('5','legitimate',None,'abstain')]
    m=score(records,allow_mock=True)
    assert m['source']=='MOCK TEST' and m['attempted_n']==5 and m['scored_n']==3
    assert m['coverage']==.6 and m['failed_n']==1 and m['abstain_n']==1
    assert m['binary']['confusion_matrix']==[[1,0],[1,1]]
    assert m['binary']['accuracy']==pytest.approx(2/3)


def test_mock_metrics_rejected_by_default():
    with pytest.raises(ValueError,match='mock'):score([toy('1','spam','spam')])


def test_error_cannot_count_as_prediction():
    with pytest.raises(ValueError,match='contains prediction'):
        score([toy('1','spam','spam','error')],allow_mock=True)


def test_duplicate_predictions_rejected():
    with pytest.raises(ValueError,match='duplicate'):
        score([toy('1','spam','spam')]*2,allow_mock=True)


@pytest.mark.mock
def test_pairing_different_subset_and_fingerprint():
    a=[toy('1','legitimate','legitimate'),toy('2','spam','spam')]
    b=[toy('1','legitimate','spam'),toy('3','spam','spam')]
    m=paired_comparison(a,b,bootstraps=20,allow_mock=True)
    assert m['paired_success_n']==1 and m['accuracy_delta_a_minus_b']==1
    a[0]['metadata']['dataset_sha256']='a';b[0]['metadata']['dataset_sha256']='b'
    with pytest.raises(ValueError,match='mismatch'):paired_comparison(a,b,allow_mock=True)


@pytest.mark.mock
def test_declared_spam_ablation_preserves_other_conditions():
    a=[toy('1','spam','spam')];b=[toy('1','spam','legitimate')]
    for rows,spam in ((a,True),(b,False)):
        rows[0].update(provider='mock',model_id='mock')
        rows[0]['metadata'].update(spam_prompt=spam,evidence_mode='frozen_snapshot',prompt_version='fixture',
                                   prompt_sha256=str(spam),evidence_sha256='same')
    with pytest.raises(ValueError):paired_comparison(a,b,allow_mock=True)
    result=paired_comparison(a,b,allow_mock=True,comparison_kind='spam',bootstraps=20)
    assert result['status']=='MOCK TEST' and result['comparison_kind']=='spam'


@pytest.mark.mock
def test_mismatched_decoding_cannot_be_paired():
    a=[toy('1','spam','spam')];b=[toy('1','spam','spam')]
    a[0]['metadata']['shared_settings_sha256']='different-a'
    b[0]['metadata']['shared_settings_sha256']='different-b'
    with pytest.raises(ValueError,match='decoding'):paired_comparison(a,b,allow_mock=True)


def test_dataset_group_splits_and_raw_untouched():
    p=Path('data/dataset.csv');before=file_hash(p)
    audit,manifest=audit_and_manifest(p)
    assert before==file_hash(p)==manifest['dataset_sha256']
    assert audit['n']==1200 and audit['exact_duplicate_excess']==13
    assert len(audit['invalid_metadata'])==2
    groups={}
    for row in manifest['entries']:
        groups.setdefault(row['group_id'],set()).add(row['split'])
    assert all(len(s)==1 for s in groups.values())
    rows=load_dataset(p)
    assert [r['sample_id'] for r in select_samples(rows,manifest,limit=100)]==[
        r['sample_id'] for r in select_samples(rows,manifest,limit=100)]
    observed=json.loads(Path('data/manifests/runtime_exposures.json').read_text())
    groups={r['group_id'] for r in manifest['entries'] if r['sample_id'] in observed['sample_ids']}
    excluded={r['sample_id'] for r in manifest['entries'] if r['group_id'] in groups}
    assert not excluded & {r['sample_id'] for r in select_samples(rows,manifest,split='test')}


@pytest.mark.mock
def test_resume_is_idempotent_and_conditions_do_not_mix(tmp_path):
    config=ExperimentConfig.model_validate(json.loads(Path('experiments/configs/Q1.json').read_text()))
    factory=lambda c:MockAdapter()
    out,meta=execute(config,limit=2,out_root=tmp_path,adapter_factory=factory,execution_kind='mock')
    records=read_predictions(out/'predictions.jsonl')
    assert len(records)==2 and meta['success_n']==2
    out2,meta2=execute(config,limit=2,out_root=tmp_path,adapter_factory=factory,execution_kind='mock')
    assert out==out2 and len(read_predictions(out2/'predictions.jsonl'))==2
    assert meta2['cumulative_calls']==meta['cumulative_calls']
    def must_not_construct(c):pytest.fail('Completed resume must not contact or construct a model')
    _,same=execute(config,limit=2,out_root=tmp_path,adapter_factory=must_not_construct,execution_kind='mock')
    assert same==meta2
    altered=config.model_copy(update={'spam_prompt':False})
    other,_=execute(altered,limit=2,out_root=tmp_path,adapter_factory=factory,execution_kind='mock')
    assert other!=out
    altered=config.model_copy(update={'seed':43})
    other2,_=execute(altered,limit=2,out_root=tmp_path,adapter_factory=factory,execution_kind='mock')
    assert other2!=out


@pytest.mark.mock
def test_model_digest_change_cannot_mix_on_error_resume(tmp_path):
    config=ExperimentConfig.model_validate(json.loads(Path('experiments/configs/Q1.json').read_text()))
    def factory(digest):
        def make(c):
            a=MockAdapter(fail='TIMEOUT');a.runtime={'model_digest':digest,'ollama_version':'MOCK'};return a
        return make
    out,_=execute(config,limit=1,out_root=tmp_path,adapter_factory=factory('A'),execution_kind='mock')
    before=(out/'predictions.jsonl').read_bytes()
    out2,m=execute(config,limit=1,out_root=tmp_path,adapter_factory=factory('B'),execution_kind='mock',retry_errors=True)
    assert out==out2 and m['status']=='BLOCKED_RUNTIME_CHANGE'
    assert before==(out/'predictions.jsonl').read_bytes()


def test_lock_and_checkpoint_integrity(tmp_path):
    p=tmp_path/'run.lock'
    with run_lock(p):
        with pytest.raises(ValueError,match='locked'):
            with run_lock(p):pass
    assert not p.exists()
    p=tmp_path/'x.jsonl'
    write_predictions(p,[{'sample_id':'a','run_id':'run1'}])
    with pytest.raises(ValueError,match='another run'):read_predictions(p,'run2')


def test_legacy_fallback_is_not_scored(capsys):
    from experiments.evaluate import evaluate
    evaluate('mock',{0:{'label':'smishing','category':True,'detection_failed':True}})
    assert 'scored: 0' in capsys.readouterr().out
