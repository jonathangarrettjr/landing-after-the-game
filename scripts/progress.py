"""Estimate remaining render hours from observed shots. Does not control or start any job."""
import statistics as st, json, datetime, argparse
from pathlib import Path
from shoot import plans, WORK, complete, photo
pa=argparse.ArgumentParser()
pa.add_argument('--folder',default='reel')
pa.add_argument('--first',default=1,type=int)
pa.add_argument('--latest',action='store_true')
pa.add_argument('--verify',action='store_true')
args=pa.parse_args()
folder=WORK/args.folder
hist=WORK/'logs'/(args.folder+'-times.jsonl')
progress={}
if hist.is_file():
    for txt in hist.read_text(encoding='utf8').splitlines():
        if txt.strip():
            try:
                x=json.loads(txt)
                progress[x['frame']]=x
            except ValueError:pass
if not progress:print('No coverage yet')
else:
    x=list(progress.values())[-1]
    start=datetime.datetime.fromisoformat(next(iter(progress.values()))['time'])
    start-=datetime.timedelta(seconds=list(progress.values())[0]['wall_s'])
    now=datetime.datetime.now().astimezone()
    devices=[q.get('devices') for q in progress.values() if q.get('devices')]
    temperatures=[float(d['temp']) for d in devices if d['temp'].isdigit()]
    elapsed=(now-start).total_seconds()
    print('Frame',x['frame'],x['time'],x['name'],x['frame_s'],'s. Time since last',round((now-datetime.datetime.fromisoformat(x['time'])).total_seconds()),'s')
    print('Recent frame average',round(st.mean(q['wall_s'] for q in list(progress.values())[-32:]),2))
    if temperatures:print('GPU',min(temperatures),'-',max(temperatures),'°C',devices[-1].get('MiB'),'MiB last check')
    ratios=[];current=[];known=0;unseen=0;missing=[]
    total=sum(max(0,p['end']-max(p['start'],args.first)+1) for p in plans())
    for p in plans():
        ids=list(range(max(args.first,p['start']),p['end']+1))
        if not ids:continue
        records=[progress[k] for k in ids if k in progress]
        recorded=len(records)
        if recorded:
            bad=[r['frame'] for r in records if not complete(photo(folder,r['frame']),args.verify)] if args.verify else []
            if bad:missing.extend(bad)
            costs=[r['wall_s'] for r in records]
            av=st.mean(costs);mx=max(costs)
            if not args.latest:print(p['name'],recorded,'/',len(ids),'mean',round(av,2),'max',round(mx,2))
            current.append((recorded,av/p['expected']))
            ratios.extend([av/p['expected']]*recorded)
            av*=((p['spp']/records[-1]['spp'])**.89)
            known+=av*(len(ids)-recorded)
        else:unseen+=len(ids)*p['expected']
    actual=sum(x['wall_s'] for x in progress.values())
    relative=st.mean(ratios);score=1+min(1,len(ratios)/1400)*(relative-1.)
    estimate=known+unseen*score
    print(len(progress),'/',total,'completed. Elapsed',round(elapsed/3600,3),'h. Processing time',round(actual/3600,3),'h. Missing',missing[:12])
    print('Pace ratio for completed shots',round(relative,3),'weighted estimate',round(estimate/3600,3),'hours remaining. ETA', (now+datetime.timedelta(seconds=estimate)).isoformat(timespec='minutes'))
