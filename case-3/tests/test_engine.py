from pathlib import Path
from decimal import Decimal
import shutil,pytest
import engine
from engine import analyze,colour,config,parse,run,FIELDS
BASE=Path(__file__).resolve().parents[1]
def test_sample(tmp_path,monkeypatch):
    monkeypatch.setattr(engine,'RUNTIME',tmp_path);shutil.copy(BASE/'sample_data/daily_sample.csv',tmp_path/'input.csv')
    out=run(tmp_path,{'data':'input.csv','fc':'TEST'});rows={r['Date']:r for r in out['Daily P&L']}
    assert rows['Day 90']['Anomaly count']==0
    assert rows['Day 69']['Status']=='Red' and abs(rows['Day 69']['CM2 %']-9.5833)<.001
    assert rows['Day 3']['Status']=='Green' and rows['Day 3']['Anomaly count']>0
    assert rows['Day 101']['Status']=='Blue'
    assert (tmp_path/'report.xlsx').exists()
    assert len(out['Central dashboard'])==6
    assert out['Manager digests'][0]['Delivery']=='Preview'
def test_boundaries():
    assert [colour(Decimal(str(x))) for x in [11.999,12,14.999,15,30,30.001,32.999,33,33.001]]==['Red','Yellow','Yellow','Green','Green','Yellow','Yellow','Yellow','Blue']
def test_unseen():
    row={'FC':'NEW','Date':'2026-01-01',**dict(zip(FIELDS,map(Decimal,[200000,52000,12000,22000,32000,12000,22000])))}
    result,anomalies=analyze(row,config());assert result['CM1 %']==68 and result['CM2 %']==24 and not anomalies

def test_invalid(tmp_path):
    p=tmp_path/'zero.csv';p.write_text('Day,'+','.join(FIELDS)+'\n1,0,1,1,1,1,1,1\n')
    with pytest.raises(ValueError,match='Revenue must be positive'):parse(p,{'fc':'X'})
def test_all_100_days(tmp_path,monkeypatch):
    monkeypatch.setattr(engine,'RUNTIME',tmp_path);shutil.copy(BASE/'sample_data/prozo_100_days_reconstructed.csv',tmp_path/'input.csv')
    original = BASE / 'sample_data' / 'Case Study 3.xlsx'
    assert parse(original, {'fc': 'TEST'}) == parse(tmp_path / 'input.csv', {'fc': 'TEST'})
    out=run(tmp_path,{'data':'input.csv','fc':'TEST'});assert {r['Status']:r['Days'] for r in out['Summary']}=={'Red':3,'Yellow':11,'Green':86,'Blue':0}
    assert sum(r['Anomaly count']==0 for r in out['Daily P&L'])==1
    assert len(out['Manager digests']) == 100
    day_three = [a for a in out['Anomalies'] if a['Date'] == 'Day 3']
    assert day_three and all(a['Line Item'] not in ('CM1', 'CM2') for a in day_three)
    assert 'Equipment Rentals' in day_three[0]['Insight'] and 'Recommended action:' in day_three[0]['Insight']

def test_margin_tolerance_is_strict():
    costs = [1000, 270, 110, 120, 140, 80, 160]
    row = {'FC': 'X', 'Date': 'Day 1', **dict(zip(FIELDS, map(Decimal, costs)))}
    _, anomalies = analyze(row, config())
    assert not {'CM1', 'CM2'} & {anomaly['Line Item'] for anomaly in anomalies}
    row['Packaging'] += Decimal('0.01')
    _, anomalies = analyze(row, config())
    assert {'CM1', 'CM2'} <= {anomaly['Line Item'] for anomaly in anomalies}
def test_delivery_and_dedup(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, 'RUNTIME', tmp_path)
    monkeypatch.setenv('TEST_WHATSAPP_TO', '+15550100101')
    monkeypatch.setenv('WHATSAPP_PHONE_NUMBER_ID', '123456789')
    for name in ('WHATSAPP_ACCESS_TOKEN', 'WHATSAPP_API_VERSION', 'WHATSAPP_TEMPLATE_NAME', 'WHATSAPP_TEMPLATE_LANGUAGE'):
        monkeypatch.delenv(name, raising=False)

    calls = []
    responses = iter([(400, b'{}'), (200, b'{"messages": [{"id": "wamid.test"}]}')])

    def post(url, **kwargs):
        calls.append((url, kwargs))
        response = engine.requests.Response()
        response.status_code, response._content = next(responses)
        return response

    monkeypatch.setattr(engine.requests, 'post', post)
    row = {
        'FC': 'X', 'Date': '2026-01-02', 'Status': 'Red', 'CM1': 50, 'CM2': 10,
        'Insight': 'Example\nwith a trend', 'Previous 7-day mean CM2 %': 16.5,
    }
    rows = [row, dict(row, Date='2026-01-01'), dict(row, FC='UNMAPPED')]
    cfg = {'manager_whatsapp_env': {'X': 'TEST_WHATSAPP_TO'}}

    assert engine.notify(rows, cfg, False)[0]['Delivery'] == 'Preview'
    assert [digest['Delivery'] for digest in engine.notify(rows, cfg, True)] == ['Draft ready', 'Not sent', 'Preview']
    assert [digest['Delivery'] for digest in engine.notify(rows, cfg, True, 'business')] == ['Not sent', 'Not sent', 'Preview']
    assert not calls

    monkeypatch.setenv('WHATSAPP_ACCESS_TOKEN', 'fake-token')
    assert engine.notify(rows, cfg, True, 'business')[0]['Delivery'] == 'Failed'
    assert engine.notify(rows, cfg, True, 'business')[0]['Delivery'] == 'Sent'
    assert engine.notify(rows, cfg, True, 'business')[0]['Delivery'] == 'Already sent'
    assert len(calls) == 2
    url, request = calls[-1]
    assert url == 'https://graph.facebook.com/v25.0/123456789/messages'
    assert request['headers'] == {'Authorization': 'Bearer fake-token'}
    assert request['json'] == {
        'messaging_product': 'whatsapp',
        'recipient_type': 'individual',
        'to': '15550100101',
        'type': 'template',
        'template': {
            'name': 'fc_daily_digest',
            'language': {'code': 'en_US'},
            'components': [{
                'type': 'body',
                'parameters': [
                    {'type': 'text', 'text': value}
                    for value in ['X', '2026-01-02', '🔴 RED', 'Example with a trend', '16.50%']
                ],
            }],
        },
    }
