"""Learn advisory FC-specific historical baselines without altering prescribed targets."""
import argparse,json,statistics
from collections import defaultdict
from engine import parse,analyze,config,FIELDS,BASE

def train(path,fc):
    groups=defaultdict(list)
    for raw in parse(path,{'fc':fc}):
        r,_=analyze(raw,config());groups[r['FC']].append(r)
    out={}
    for key,rows in groups.items():
        if len(rows)<10:continue
        out[key]={}
        for metric in [x+' %' for x in FIELDS[1:]]+['CM1 %','CM2 %']:
            values=[r[metric] for r in rows];median=statistics.median(values);mad=statistics.median(abs(x-median) for x in values)
            out[key][metric]={'median':median,'mad':mad,'count':len(values)}
    return out
if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('file',type=Path);p.add_argument('--fc',default='FC-001');a=p.parse_args();out=train(a.file,a.fc)
    if not out:raise SystemExit('At least 10 historical records per FC required')
    (BASE/'learned_baselines.json').write_text(json.dumps(out,indent=2));print('Saved advisory baselines for',', '.join(out))
