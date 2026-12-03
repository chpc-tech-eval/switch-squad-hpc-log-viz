"""Inventory failures must preserve previously saved evidence."""
import json

import pytest

from scripts import inventory


@pytest.fixture
def inventory_root(tmp_path, monkeypatch):
    docs = tmp_path / 'docs'
    docs.mkdir()
    for key, path in [('ROOT', tmp_path), ('LOG_DIR', tmp_path / 'logs'),
                      ('DOCS_DIR', docs), ('JSON_OUTPUT', docs / 'inventory_results.json'),
                      ('REPORT_OUTPUT', docs / 'dataset_inventory.md')]:
        monkeypatch.setattr(inventory, key, path)
    inventory.JSON_OUTPUT.write_text('{"saved": true}', encoding='utf-8')
    inventory.REPORT_OUTPUT.write_text('Saved report', encoding='utf-8')
    return tmp_path


@pytest.mark.parametrize('input_state', ['missing', 'empty', 'nonlog'])
def test_missing_log_input_preserves_reports(inventory_root, input_state):
    if input_state != 'missing':
        inventory.LOG_DIR.mkdir()
    if input_state == 'nonlog':
        (inventory.LOG_DIR / 'README.txt').write_text('No logs here')
    before = [p.read_bytes() for p in (inventory.JSON_OUTPUT, inventory.REPORT_OUTPUT)]
    with pytest.raises(SystemExit, match='No .log files found'):
        inventory.main()
    assert [p.read_bytes() for p in (inventory.JSON_OUTPUT, inventory.REPORT_OUTPUT)] == before


def test_unreadable_log_preserves_reports(inventory_root, monkeypatch):
    inventory.LOG_DIR.mkdir()
    (inventory.LOG_DIR / 'sample.log').write_text('unreadable')
    monkeypatch.setattr(inventory, 'inspect_log', lambda path: {'read_error': 'Permission denied'})
    before = [p.read_bytes() for p in (inventory.JSON_OUTPUT, inventory.REPORT_OUTPUT)]
    with pytest.raises(SystemExit, match='could not be read'):
        inventory.main()
    assert [p.read_bytes() for p in (inventory.JSON_OUTPUT, inventory.REPORT_OUTPUT)] == before


def test_readable_log_generates_inventory(inventory_root):
    inventory.LOG_DIR.mkdir()
    (inventory.LOG_DIR / 'sample.log').write_text(
        '2017-01-22 08:25, jobs_running=60, jobs_queued=2, nodes_running=484, '
        'nodes_offline=17, nodes_total=1012\n', encoding='utf-8')
    inventory.main()
    result = json.loads(inventory.JSON_OUTPUT.read_text(encoding='utf-8'))
    assert result['summary']['log_file_count'] == 1
    assert result['summary']['total_records'] == 1
    assert result['files'][0]['path'] == 'logs/sample.log'
