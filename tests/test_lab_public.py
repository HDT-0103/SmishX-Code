import json
import pytest
from experiments.recompute_public import recompute
from scripts.export_results import check_output_owner


@pytest.mark.mock
def test_public_mock_exports_are_rejected(tmp_path):
    (tmp_path/'manifest.json').write_text(json.dumps({'source':'MOCK TEST','original_manifest':{'execution_kind':'mock'}}))
    with pytest.raises(ValueError,match='genuine'):recompute(tmp_path)


def test_export_cannot_overwrite_another_run(tmp_path):
    p=tmp_path/'manifest.json';p.write_text(json.dumps({'original_manifest':{'run_id':'fixture-A'}}))
    check_output_owner(tmp_path,'fixture-A')
    with pytest.raises(ValueError,match='another run'):check_output_owner(tmp_path,'fixture-B')
    assert json.loads(p.read_text())['original_manifest']['run_id']=='fixture-A'
