"""Exercise metadata and saved output without credentials or network access."""
from datetime import datetime, timezone
from io import BytesIO
import json
from types import SimpleNamespace

from scripts import audit_github


def test_audit_records_collection_time_and_revision(tmp_path, monkeypatch):
    class CollectionClock:
        @classmethod
        def now(cls, tz):
            assert tz == timezone.utc
            return datetime(2027, 2, 8, 11, 12, 13, tzinfo=timezone.utc)

    monkeypatch.setattr(audit_github, 'datetime', CollectionClock)
    monkeypatch.setattr(audit_github, 'ROOT', tmp_path)
    (tmp_path / 'docs/evidence').mkdir(parents=True)
    def git_output(command, **kwargs):
        if command[1] == 'rev-parse':
            return 'a' * 40 + '\n'
        assert command[1:3] == ['status', '--porcelain']
        return ' M scripts/audit_github.py\n'
    monkeypatch.setattr(audit_github.subprocess, 'check_output', git_output)
    monkeypatch.setattr(audit_github.subprocess, 'run',
                        lambda *a, **k: SimpleNamespace(stdout='username=fixture\npassword=fixture\n'))
    def response(request, **kwargs):
        if '/issues?' in request.full_url:
            result = []
        elif '/actions/runs?' in request.full_url:
            result = {'workflow_runs': []}
        else:
            assert request.full_url == 'https://api.github.com/graphql'
            result = {'data': {}}
        return BytesIO(json.dumps(result).encode())
    monkeypatch.setattr(audit_github, 'urlopen', response)
    audit_github.main()
    output = json.loads((tmp_path / 'docs/evidence/github-audit.json').read_text(encoding='utf-8'))
    assert output['reviewed_on'] == '2027-02-08'
    assert output['reviewed_at'] == '2027-02-08T11:12:13+00:00'
    assert output['source_revision'] == 'a' * 40
    assert output['source_dirty'] is True
