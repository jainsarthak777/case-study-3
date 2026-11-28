"""Configurable financial calculations, anomaly workflow and durable history."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date,timedelta,datetime
from math import isfinite
from textwrap import wrap
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
import csv,json,sqlite3,os,re,hashlib
from collections import defaultdict,deque
from openpyxl import load_workbook,Workbook
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.styles import Alignment,Font,PatternFill
import requests
BASE=Path(__file__).resolve().parent
# Vercel allows temporary writes inside /tmp
RUNTIME = Path("/tmp/case-study-runtime")
RUNTIME.mkdir(parents=True, exist_ok=True)
FIELDS=['Revenue','Manpower','Packaging','Power and Fuel','FC Rent','Equipment Rentals','Overheads']
STATUS_MARKERS = {'Red': '🔴', 'Yellow': '🟡', 'Green': '🟢', 'Blue': '🔵'}
ALIASES={'day': 'Day','date':'Day','fc':'FC','fc id':'FC','fulfilment centre':'FC','fulfillment center':'FC','revenue':'Revenue','manpower':'Manpower','manpower cost':'Manpower','packaging':'Packaging','packaging cost':'Packaging','power and fuel':'Power and Fuel','power fuel':'Power and Fuel','fc rent':'FC Rent','equipment rentals':'Equipment Rentals','overheads':'Overheads'}
def norm(x):return ' '.join(re.findall(r'[a-z0-9]+',str(x or '').lower()))
def config():return json.loads((BASE/'config.json').read_text())
def dec(x):
    try:d=Decimal(str(x).replace(',','').strip())
    except (InvalidOperation,TypeError):raise ValueError(f'Invalid number: {x!r}')
    if not d.is_finite() or d<0:raise ValueError('Amounts must be finite and non-negative')
    return d

def parse(path,params):
    if path.suffix.lower()=='.csv':
        try:
            with path.open(encoding='utf-8-sig', newline='') as source:
                return parse_rows([csv.reader(source, strict=True)], params)
        except (UnicodeDecodeError, csv.Error) as error:
            raise ValueError('Could not read the CSV. Save it as a UTF-8 CSV and upload it again.') from error
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            return parse_rows((sheet.values for sheet in workbook.worksheets), params)
        finally:
            workbook.close()
    except (BadZipFile, InvalidFileException, ParseError, KeyError, OSError) as error:
        raise ValueError('Could not read the Excel workbook. Open it in Excel and save a fresh .xlsx copy.') from error


def parse_rows(sheets, params):
    result=[]; errors=[];seen=set()
    for rows in sheets:
        mapping=None
        for n,row in enumerate(rows,1):
            if mapping is None:
                m={ALIASES.get(norm(v)):i for i,v in enumerate(row) if ALIASES.get(norm(v))}
                if all(k in m for k in ['Day']+FIELDS):mapping=m
                continue
            if not any(v is not None and v!='' for v in row):continue
            try:
                def get(k):return row[mapping[k]] if k in mapping and mapping[k]<len(row) else None
                day=get('Day');fc=str(get('FC') or params.get('fc','')).strip()
                if not fc or day is None or str(day).strip()=='':raise ValueError('Missing FC or day')
                if isinstance(day,datetime):day=day.date().isoformat()
                elif isinstance(day,date):day=day.isoformat()
                elif re.fullmatch(r'\d+(?:\.0+)?',str(day)):
                    day=int(float(day));
                    if day<1:raise ValueError('Day must be positive')
                    if params.get('start_date'):day=(date.fromisoformat(params['start_date'])+timedelta(days=day-1)).isoformat()
                    else:day=f'Day {day}'
                else:day=date.fromisoformat(str(day)).isoformat()
                values={k:dec(get(k)) for k in FIELDS}
                if values['Revenue']<=0:raise ValueError('Revenue must be positive')
                key=(fc,day)
                if key in seen:raise ValueError('Duplicate FC/day')
                seen.add(key);result.append({'FC':fc,'Date':day,**values})
            except Exception as e:errors.append({'Row':n,'Issue':str(e)})
    if not result:raise ValueError('No valid daily data. '+(errors[0]['Issue'] if errors else 'Required headers not found'))
    if errors:raise ValueError(f'{len(errors)} invalid or duplicate input rows; first error: row {errors[0]["Row"]}: {errors[0]["Issue"]}. Correct file and retry.')
    return result

def colour(cm):
    return 'Red' if cm<12 else 'Yellow' if cm<15 else 'Green' if cm<=30 else 'Yellow' if cm<=33 else 'Blue'
def rounded(d):
    number = float(d)
    if not isfinite(number):
        raise ValueError('A calculated amount is too large. Check the amounts and revenue in the input.')
    return round(number, 4)
def analyze(row,cfg):
    rev=row['Revenue'];cm1=rev-row['Manpower']-row['Packaging'];cm2=rev-sum(row[k] for k in FIELDS[1:]);p1=cm1/rev*100;p2=cm2/rev*100
    result={k:(rounded(v) if isinstance(v,Decimal) else v) for k,v in row.items()}
    result.update({'CM1':rounded(cm1),'CM1 %':rounded(p1),'CM2':rounded(cm2),'CM2 %':rounded(p2),'Status':colour(p2)})
    anomalies=[]; adverse=[]; below=[]
    for k,p in [(k,row[k]/rev*100) for k in FIELDS[1:]]+[('CM1',p1),('CM2',p2)]:
        result[k+' %']=rounded(p)
        lo,hi=map(lambda v:Decimal(str(v)),cfg['targets'][k]);tol=Decimal(str(cfg['margin_tolerance_pp'])) if k in ('CM1','CM2') else Decimal(0)
        delta=p-hi if p>hi else p-lo if p<lo else Decimal(0)
        if abs(delta)>tol:
            status='Above target' if delta>0 else 'Below target'
            a={'Date':row['Date'],'FC':row['FC'],'Line Item':k,'% of Revenue':rounded(p),'Target Range':f'{lo}–{hi}%','Status':status,'Deviation pp':rounded(delta),'Impact INR':rounded(abs(delta)*rev/100)}
            anomalies.append(a)
            if k not in ('CM1','CM2'):(adverse if delta>0 else below).append(a)
    adverse.sort(key=lambda a:a['Impact INR'],reverse=True);below.sort(key=lambda a:a['Impact INR'],reverse=True)
    margins = [a for a in anomalies if a['Line Item'] in ('CM1', 'CM2')]
    contributors = ', '.join(f"{describe_breach(a)}; INR {a['Impact INR']:,.2f} excess" for a in adverse)
    low = ', '.join(describe_breach(a) for a in below)
    if result['Status'] == 'Blue':
        action = 'Check for underreported costs and reconcile postings to the source ledgers.'
    elif adverse:
        action = f"Audit {adverse[0]['Line Item']} first, then review the other breached lines."
    elif below:
        action = f"Verify unusual savings or missing invoices, starting with {below[0]['Line Item']}."
    elif margins:
        action = 'Reconcile revenue and postings, then investigate the combined cost mix.'
    else:
        action = 'Continue routine monitoring.'
    notes = [f'CM1 {p1:.2f}%, CM2 {p2:.2f}%. {len(anomalies)} anomalies.', f'Recommended action: {action}']
    if contributors:
        notes.append(f'Top cost overruns by impact: {contributors}.')
    if low:
        notes.append(f'Below-target costs: {low}.')
    if margins:
        notes.append('Margin breaches: ' + ', '.join(describe_breach(a) for a in margins) + '.')
    insight = ' '.join(notes)
    for anomaly in anomalies:
        anomaly['Insight'] = f"{describe_breach(anomaly)} against {anomaly['Target Range']}. {insight}"
    result['Anomaly count'] = len(anomalies)
    result['Insight'] = insight
    return result,anomalies

def describe_breach(anomaly):
    return (f"{anomaly['Line Item']} {anomaly['% of Revenue']:.2f}% "
            f"({abs(anomaly['Deviation pp']):.2f} pp {anomaly['Status'].lower()})")

def db():
    c=sqlite3.connect(RUNTIME/'history.sqlite',timeout=30);c.row_factory=sqlite3.Row
    c.executescript('CREATE TABLE IF NOT EXISTS history(fc TEXT,day TEXT,payload TEXT,PRIMARY KEY(fc,day)); CREATE TABLE IF NOT EXISTS deliveries(key TEXT PRIMARY KEY, status TEXT, detail TEXT);');return c

def daykey(s):return (0,int(s[4:])) if s.startswith('Day ') else (1,s)
def remember(rows):
    batches = defaultdict(dict)
    for row in rows:
        batches[row['FC']][row['Date']] = row
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        for fc, batch in batches.items():
            stored = (json.loads(item['payload']) for item in c.execute('SELECT payload FROM history WHERE fc=?', (fc,)))
            merged = {row['Date']: row for row in stored}
            merged.update(batch)
            prior = deque(maxlen=7)
            for day in sorted(merged, key=daykey):
                row = merged[day]
                # Recompute later history when an earlier day is added or corrected.
                mean = round(sum(prior) / len(prior), 2) if prior else None
                if day in batch or row.get('Previous 7-day mean CM2 %') != mean:
                    row['Previous 7-day mean CM2 %'] = mean
                    c.execute('INSERT OR REPLACE INTO history VALUES (?,?,?)', (fc, day, json.dumps(row)))
                prior.append(row['CM2 %'])
def history():
    with db() as c:
        rows = (json.loads(item['payload']) for item in c.execute('SELECT payload FROM history'))
        return sorted(rows, key=lambda row: (row['FC'], daykey(row['Date'])))

def send_whatsapp(recipient, row):
    token = os.getenv('WHATSAPP_ACCESS_TOKEN', '').strip()
    sender = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '').strip()
    version = os.getenv('WHATSAPP_API_VERSION', 'v25.0').strip()
    template = os.getenv('WHATSAPP_TEMPLATE_NAME', 'fc_daily_digest').strip()
    language = os.getenv('WHATSAPP_TEMPLATE_LANGUAGE', 'en_US').strip()
    if not all((token, sender, version, template, language)):
        return 'Not sent', 'Configure the WhatsApp Cloud API sender and template'
    if not re.fullmatch(r'[0-9]+', sender) or not re.fullmatch(r'v[0-9]+\.[0-9]+', version):
        return 'Not sent', 'Invalid WhatsApp phone number ID or Graph API version'

    mean = row.get('Previous 7-day mean CM2 %')
    trend = f'{mean:.2f}%' if mean is not None else 'No prior records'
    status = row['Status']
    values = [row['FC'], row['Date'], f'{STATUS_MARKERS[status]} {status.upper()}', row['Insight'], trend]
    # Keep parameters single-line and leave room for the labels in the 1024-character body.
    parameters = []
    for value, limit in zip(values, (80, 32, 12, 680, 32)):
        value = ' '.join(value.split())
        parameters.append({'type': 'text', 'text': value if len(value) <= limit else value[:limit - 1] + '…'})
    payload = {
        'messaging_product': 'whatsapp',
        'recipient_type': 'individual',
        'to': recipient,
        'type': 'template',
        'template': {
            'name': template,
            'language': {'code': language},
            'components': [{'type': 'body', 'parameters': parameters}],
        },
    }
    try:
        response = requests.post(
            f'https://graph.facebook.com/{version}/{sender}/messages',
            headers={'Authorization': f'Bearer {token}'},
            json=payload,
            timeout=10,
            allow_redirects=False,
        )
        response.raise_for_status()
    except requests.HTTPError as error:
        return 'Failed', f'WhatsApp rejected the request (HTTP {error.response.status_code})'
    except requests.RequestException:
        return 'Failed', 'WhatsApp request failed; check before retrying'

    try:
        message_id = response.json()['messages'][0]['id']
    except (ValueError, KeyError, IndexError, TypeError):
        message_id = None
    if isinstance(message_id, str) and message_id:
        return 'Sent', 'WhatsApp accepted message'
    return 'Failed', 'WhatsApp response did not include a message ID'

def whatsapp_recipient(fc, cfg):
    env = cfg.get('manager_whatsapp_env', {}).get(fc)
    recipient = os.getenv(env, '').strip().removeprefix('+') if env else ''
    if not recipient:
        raise ValueError('Configure a manager-specific WhatsApp number environment variable')
    if not re.fullmatch(r'[1-9][0-9]{1,14}', recipient):
        raise ValueError('Use an international WhatsApp number with country code and digits only')
    return recipient


def notify(rows,cfg,enabled,mode='personal'):
    latest={}
    for r in rows:
        if r['FC'] not in latest or daykey(r['Date'])>daykey(latest[r['FC']]['Date']):latest[r['FC']]=r
    out=[]
    for r in sorted(rows, key=lambda row: daykey(row['Date']), reverse=True):
        fc, status = r['FC'], r['Status']
        text=f"{STATUS_MARKERS[status]} {status.upper()} | {fc} | {r['Date']}\n{r['Insight']}"
        if r.get('Previous 7-day mean CM2 %') is not None:text+=f"\nPrevious 7-record average CM2: {r['Previous 7-day mean CM2 %']}%"
        state,detail='Preview','Notification not requested'
        if enabled and r is not latest[fc]:
            detail = 'Historical preview. Only the latest day per FC is selected for delivery.'
        elif enabled:
            try:
                recipient = whatsapp_recipient(fc, cfg)
            except ValueError as error:
                state, detail = 'Not sent', str(error)
            else:
                if mode == 'personal':
                    state, detail = 'Draft ready', 'Open in WhatsApp from this job and press Send'
                elif mode == 'business':
                    state, detail = deliver_whatsapp_business(recipient, r)
                else:
                    state, detail = 'Not sent', 'Choose personal or business WhatsApp delivery'
        out.append({'FC':fc,'Date':r['Date'],'Status':r['Status'],'Delivery':state,'Detail':detail,'Digest':text})
    return out


def deliver_whatsapp_business(recipient, row):
    identity = ['whatsapp', recipient, row['FC'], row['Date'], row['CM1'], row['CM2'], row['Insight']]
    key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    with db() as c:
        old = c.execute('SELECT status FROM deliveries WHERE key=?', (key,)).fetchone()
        if old and old['status'] == 'Sent':
            return 'Already sent', 'Duplicate suppressed'
        state, detail = send_whatsapp(recipient, row)
        if state in ('Sent', 'Failed'):
            c.execute('INSERT OR REPLACE INTO deliveries VALUES (?,?,?)', (key, state, detail))
    return state, detail

def export(path,tables):
    wb=Workbook();wb.remove(wb.active)
    colors={'Red':'FECACA','Yellow':'FEF08A','Green':'BBF7D0','Blue':'BFDBFE'}
    for title,rows in tables.items():
        ws=wb.create_sheet(title[:31])
        keys = list(rows[0]) if rows else []
        if title == 'Anomalies' and not keys:
            keys = ['Date', 'FC', 'Line Item', '% of Revenue', 'Target Range', 'Status',
                    'Deviation pp', 'Impact INR', 'Insight']
        if not keys:
            continue
        ws.append(keys)
        text_columns = [index for index, key in enumerate(keys, 1) if key in ('Insight', 'Digest', 'Detail')]
        status_column = keys.index('Status') + 1 if 'Status' in keys else None
        wrap_text = Alignment(vertical='top', wrap_text=True)
        for row_number, row in enumerate(rows, start=2):
            ws.append([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in (row.get(k) for k in keys)])
            if status_column and row['Status'] in colors:
                ws.cell(row_number, status_column).fill = PatternFill('solid', fgColor=colors[row['Status']])
            if text_columns:
                lines = 1
                for index in text_columns:
                    cell = ws.cell(row_number, index)
                    cell.alignment = wrap_text
                    text = str(cell.value or '')
                    lines = max(lines, sum(max(1, len(wrap(line, width=64))) for line in text.splitlines()))
                ws.row_dimensions[row_number].height = min(409, 15 * lines + 4)
        for c in ws[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='244E91')
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(70,max(14,max(len(str(c.value or '')) for c in col)+2))
    wb.save(path)
def run(folder,params,progress=lambda p,m:None):
    cfg=config();raw=parse(folder/params['data'],params);progress(25,'Calculating P&L and checking targets')
    rows=[];anomalies=[]
    for r in sorted(raw,key=lambda r:(r['FC'],daykey(r['Date']))):
        result,a=analyze(r,cfg);rows.append(result);anomalies.extend(a)
    progress(55,'Retrieving historical context and persisting records')
    baseline_file=BASE/'learned_baselines.json'
    baselines=json.loads(baseline_file.read_text()) if baseline_file.exists() else {}
    for r in rows:
        hints=[]
        for metric,stats in baselines.get(r['FC'],{}).items():
            if metric in r and abs(r[metric]-stats['median'])>max(3*1.4826*stats['mad'],1):
                hints.append(f'{metric}: unusual versus historical median {stats["median"]:.2f}%')
        r['Advisory learned trend']='; '.join(hints) or 'None'
        if hints:r['Insight']+=' Historical advisory: '+r['Advisory learned trend']
    remember(rows)
    progress(75, 'Preparing manager digests')
    digests = notify(rows, cfg, params.get('notify', False), params.get('whatsapp_mode', 'personal'))
    summary=[{'Status':s,'Days':sum(r['Status']==s for r in rows)} for s in ['Red','Yellow','Green','Blue']]
    tables={'Summary':summary,'Daily P&L':rows,'Anomalies':anomalies,'Manager digests':digests,'Central dashboard':history()}
    export(folder/'report.xlsx',tables);(folder/'result.json').write_text(json.dumps(tables,ensure_ascii=False),encoding='utf-8');return tables
