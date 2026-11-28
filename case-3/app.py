from pathlib import Path
from urllib.parse import quote
from typing import Annotated
import sqlite3, json, uuid, time
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from engine import config, run, whatsapp_recipient
BASE = Path(__file__).resolve().parent

# Use Vercel's writable temporary directory
DATA = Path("/tmp/case-study-data")
DATA.mkdir(parents=True, exist_ok=True)

DB = DATA / 'jobs.sqlite'
POOL=ThreadPoolExecutor(max_workers=1)
PAGE_SIZE = 50
def connect():
    c=sqlite3.connect(DB,timeout=30); c.row_factory=sqlite3.Row; return c
def init():
    load_dotenv(BASE / '.env', encoding='utf-8-sig')
    with connect() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, status TEXT, progress INTEGER, message TEXT, params TEXT, created REAL)')
def update(j,status,progress,message):
    with connect() as c: c.execute('UPDATE jobs SET status=?,progress=?,message=? WHERE id=?',(status,progress,message,j))
def worker(j,params):
    update(j,'running',5,'Validating input')
    try:
        run(DATA/j,params,lambda p,m:update(j,'running',p,m))
        update(j,'completed',100,'Report ready')
    except Exception as e:
        update(j,'failed',100,str(e)[:500])
@asynccontextmanager
async def lifespan(app):
    init()
    with connect() as c:
        jobs=c.execute("SELECT id,params FROM jobs WHERE status IN ('queued','running')").fetchall()
    for j in jobs: POOL.submit(worker,j['id'],json.loads(j['params']))
    yield
app=FastAPI(lifespan=lifespan)
templates=Jinja2Templates(directory=str(BASE/'templates'))
@app.get('/',response_class=HTMLResponse)
def home(request:Request):
    return render_home(request)

def render_home(request, upload_error=None, status_code=200):
    with connect() as c: jobs=[dict(x) for x in c.execute('SELECT id,status,progress,message FROM jobs ORDER BY created DESC')]
    return templates.TemplateResponse(request=request, name='index.html', status_code=status_code,
                                      context={'jobs': jobs, 'upload_error': upload_error})
def job_info(j):
    with connect() as c: row=c.execute('SELECT id,status,progress,message FROM jobs WHERE id=?',(j,)).fetchone()
    if not row: raise HTTPException(404,'Job not found')
    return dict(row)

@app.get('/api/jobs/{j}')
def job(j: str, section: str | None = None, page: Annotated[int, Query(ge=1)] = 1):
    info = job_info(j)
    path = DATA / j / 'result.json'
    if info['status'] != 'completed' or not path.exists():
        return info
    result = json.loads(path.read_text(encoding='utf-8'))
    if section is None:
        info['result'] = result
    elif section == '':
        info['sections'] = list(result)
    else:
        if section not in result:
            raise HTTPException(404, 'Report section not found')
        offset = (page - 1) * PAGE_SIZE
        rows = result[section]
        info.update(rows=rows[offset:offset + PAGE_SIZE], offset=offset, total=len(rows))
    return info

@app.get('/download/{j}')
def download(j:str):
    info=job_info(j)
    p=DATA/j/'report.xlsx'
    if info['status']!='completed' or not p.exists(): raise HTTPException(404,'Report not ready')
    return FileResponse(p,filename='report.xlsx')

@app.get('/jobs/{j}/whatsapp/{index}')
def whatsapp_draft(j: str, index: int):
    info = job(j)
    digests = info.get('result', {}).get('Manager digests', [])
    if not 0 <= index < len(digests) or digests[index]['Delivery'] != 'Draft ready':
        raise HTTPException(404, 'WhatsApp draft not available')
    digest = digests[index]
    try:
        recipient = whatsapp_recipient(digest['FC'], config())
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    draft = quote(digest['Digest'], safe='')
    return RedirectResponse(f'https://wa.me/{recipient}?text={draft}', headers={'Cache-Control': 'no-store'})

async def submit(files,params):
    j=uuid.uuid4().hex; folder=DATA/j; folder.mkdir()
    try:
        for upload,name,allowed in files:
            suffix=Path(upload.filename or '').suffix.lower()
            if suffix not in allowed: raise ValueError(f'{name}: unsupported extension')
            total=0
            with (folder/(name+suffix)).open('wb') as f:
                while chunk:=await upload.read(1024*1024):
                    total+=len(chunk)
                    if total>50*1024*1024: raise ValueError('File exceeds 50 MB')
                    f.write(chunk)
            if not total: raise ValueError(f'{name}: empty file')
            params[name]=name+suffix
    except Exception as e:
        import shutil; shutil.rmtree(folder,ignore_errors=True); raise HTTPException(400,str(e))
    with connect() as c: c.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?)',(j,'queued',0,'Waiting for worker',json.dumps(params),time.time()))
    POOL.submit(worker,j,params)
    return RedirectResponse('/?job='+j,status_code=303)
@app.post('/upload')
async def upload(request: Request, data:UploadFile=File(...),fc:str=Form('FC-001'),start_date:str=Form(''),notify:str=Form('')):
    if notify not in ('', 'personal', 'business', 'yes'):
        raise HTTPException(422, 'Unknown WhatsApp delivery option')
    params = {'fc': fc, 'start_date': start_date, 'notify': bool(notify),
              'whatsapp_mode': 'business' if notify == 'business' else 'personal'}
    try:
        return await submit([(data,'data',{'.xlsx','.csv'})], params)
    except HTTPException as error:
        if error.status_code == 400 and 'text/html' in request.headers.get('accept', ''):
            return render_home(request, error.detail, error.status_code)
        raise

@app.get('/dashboard',response_class=HTMLResponse)
def dashboard_page(request: Request, page: Annotated[int, Query(ge=1)] = 1):
    from engine import history
    rows = history()
    offset = (page - 1) * PAGE_SIZE
    return templates.TemplateResponse(request=request, name='dashboard.html', context={
        'rows': rows[offset:offset + PAGE_SIZE], 'page': page, 'has_next': offset + PAGE_SIZE < len(rows),
    })

@app.get('/api/dashboard')
def dashboard():
    from engine import history
    return history()

if __name__=='__main__':
    import uvicorn; uvicorn.run(app,host='127.0.0.1',port=8003)
