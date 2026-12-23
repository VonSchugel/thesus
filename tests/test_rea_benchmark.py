"""Contract checks for the opt-in, separately installed REA benchmark."""

import json
import subprocess

import pytest

from scripts import demo_reverse_engineering as demo


def stage_cli(tmp_path, version):
    cli = tmp_path / 'scripts' / 'rea.mjs'
    cli.parent.mkdir()
    cli.touch()
    (tmp_path / 'package.json').write_text(
        json.dumps({'name': 'rea-agents', 'version': version}), encoding='utf-8')
    return cli


def test_stale_rea_is_rejected_before_launch(tmp_path, monkeypatch):
    cli = stage_cli(tmp_path, '6.8.0')
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: pytest.fail('stale CLI launched'))
    with pytest.raises(ValueError, match='clean installation'):
        demo.measure_rea(tmp_path / 'node', cli, tmp_path, 1)


def test_rea_requires_complete_source_located_graph(tmp_path, monkeypatch):
    cli = stage_cli(tmp_path, demo.REA_VERSION)
    record = {'operation': 'analyze_javascript_application', 'evidence_id': 'ev_' + 'a' * 64,
              'limitations': ['synthetic'], 'normalized_result': {'summary': {}}}

    def execute(command, **kwargs):
        assert command == [str(tmp_path / 'node'), str(cli), 'analyze-javascript-application',
                           str(tmp_path), '--json', '--detail', 'complete']
        assert kwargs['check'] and kwargs['timeout'] > 0
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(record).encode())

    monkeypatch.setattr(subprocess, 'run', execute)
    with pytest.raises(ValueError, match='inline REA graph'):
        demo.measure_rea(tmp_path / 'node', cli, tmp_path, 1)
    obs = {'label': 'invoice:total', 'evidence': {'location': {'value': {'source': 'main.cjs'}}}}
    record['normalized_result']['graph'] = {'nodes': [{'observations': [obs]}]}
    result = demo.measure_rea(tmp_path / 'node', cli, tmp_path, 1)
    assert result['rea_version'] == demo.REA_VERSION
    assert result['distinct_evidence_ids'] == 1
