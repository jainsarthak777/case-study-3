"""Poll inbox/ for daily files and record each completed content hash."""
import time,shutil,hashlib,json
from engine import BASE,config
from app import init,connect,worker,DATA

def scan():
    cfg=config();inbox=BASE/'inbox';inbox.mkdir(exist_ok=True)
    for p in sorted(inbox.iterdir()):
        if p.suffix.lower() not in ('.csv','.xlsx') or not p.is_file():continue
        j='monitor-'+hashlib.sha256(p.read_bytes()).hexdigest()[:32]
        with connect() as c:old=c.execute('SELECT status FROM jobs WHERE id=?',(j,)).fetchone()
        if old and old['status']=='completed':continue
        folder=DATA/j;folder.mkdir(exist_ok=True);name='data'+p.suffix.lower();shutil.copy2(p,folder/name)
        params={'data':name,'fc':cfg['default_fc'],'start_date':cfg['start_date'],'notify':True,
                'whatsapp_mode':cfg.get('monitor_whatsapp_mode','personal')}
        with connect() as c:c.execute('INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?)',(j,'queued',0,'Scheduled intake',json.dumps(params),time.time()))
        worker(j,params)
        with connect() as c:status=c.execute('SELECT status FROM jobs WHERE id=?',(j,)).fetchone()['status']
        print(p.name,status,flush=True)
if __name__=='__main__':
    init()
    while True:
        try:scan()
        except Exception as e:print('Monitor error:',e,flush=True)
        time.sleep(config()['monitor_interval_seconds'])
