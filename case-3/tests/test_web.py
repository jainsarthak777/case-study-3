from pathlib import Path
from threading import Event
from urllib.parse import parse_qs, urlsplit
import time
from fastapi.testclient import TestClient
import app as module
import engine
BASE=Path(__file__).resolve().parents[1]


def wait_for_result(client, path):
    for _ in range(100):
        info = client.get(path).json()
        if info['status'] in ('completed', 'failed'):
            return info
        time.sleep(.05)
    raise AssertionError(f'Timed out waiting for {path}')


def test_web(tmp_path,monkeypatch):
    monkeypatch.setattr(module,'DATA',tmp_path);monkeypatch.setattr(module,'DB',tmp_path/'jobs.sqlite')
    monkeypatch.setattr(module, 'BASE', tmp_path)
    (tmp_path / '.env').write_text('WHATSAPP_FC_001_TO=+15550100101\n', encoding='utf-8-sig')
    monkeypatch.setenv('WHATSAPP_FC_001_TO', '')
    monkeypatch.delenv('WHATSAPP_FC_001_TO')
    monkeypatch.setattr(engine, 'RUNTIME', tmp_path)
    files = {'data': ('input.csv', (BASE / 'sample_data/prozo_extended.csv').read_bytes(), 'text/csv')}
    release_worker = Event()
    run = module.run

    def slow_run(*args, **kwargs):
        assert release_worker.wait(timeout=5)
        return run(*args, **kwargs)

    monkeypatch.setattr(module, 'run', slow_run)
    with TestClient(module.app) as client:
        home = client.get('/')
        assert home.status_code == 200
        assert 'My WhatsApp (review and send)' in home.text
        r=client.post('/upload',files=files,data={'notify':'personal'},follow_redirects=False);assert r.status_code==303
        j=r.headers['location'].split('=')[1]
        path = '/api/jobs/' + j
        try:
            assert client.get(path, params={'section': ''}).json()['status'] in ('queued', 'running')
            assert client.get('/').status_code == 200
        finally:
            release_worker.set()
        status = wait_for_result(client, path)
        assert status['status']=='completed',status
        digest = status['result']['Manager digests'][0]
        assert digest['Delivery'] == 'Draft ready'
        assert digest['Digest'].startswith('🔵 BLUE')
        draft = client.get(f'/jobs/{j}/whatsapp/0', follow_redirects=False)
        assert draft.status_code == 307
        link = urlsplit(draft.headers['location'])
        assert (link.scheme, link.netloc, link.path) == ('https', 'wa.me', '/15550100101')
        assert parse_qs(link.query)['text'] == [digest['Digest']]
        assert client.get(f'/jobs/{j}/whatsapp/-1', follow_redirects=False).status_code == 404
        assert client.get('/download/'+j).status_code==200
        assert client.get('/?job='+j).status_code==200
        assert 'Manager digests' in client.get(path, params={'section': ''}).json()['sections']
        second_page = client.get(path, params={'section': 'Daily P&L', 'page': 2}).json()
        assert (second_page['total'], second_page['offset'], len(second_page['rows'])) == (101, 50, 50)
        assert second_page['rows'][0]['Date'] == 'Day 51'
        assert 'Day 51' in client.get('/dashboard?page=2').text

    with TestClient(module.app) as client:
        assert client.get(path, params={'section': ''}).json()['status'] == 'completed'
        assert j[:12] in client.get('/').text


def test_web_upload_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'BASE', tmp_path)
    monkeypatch.setattr(module, 'DATA', tmp_path)
    monkeypatch.setattr(module, 'DB', tmp_path / 'jobs.sqlite')
    monkeypatch.setattr(engine, 'RUNTIME', tmp_path)
    with TestClient(module.app) as client:
        empty = client.post('/upload', files={'data': ('empty.csv', b'', 'text/csv')},
                            headers={'accept': 'text/html'})
        assert empty.status_code == 400
        assert 'empty file' in empty.text and 'New analysis' in empty.text
        invalid = client.post('/upload', files={'data': ('bad.xlsx', b'corrupt')}, follow_redirects=False)
        assert invalid.status_code == 303
        failed = wait_for_result(client, '/api/jobs/' + invalid.headers['location'].split('=')[1])
        assert failed['status'] == 'failed'
        assert 'Could not read the Excel workbook' in failed['message']
