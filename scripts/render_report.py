"""Summarize the local frame log, counting each finished movie frame once.
This report measures frame work. Breaks between batches, proofs, stills, and
the edit are separate. There is no billing information in the renderer log.
"""
from pathlib import Path
import json,sys,statistics as stats,csv,datetime as dt,math,argparse
from shoot import WORK,plans,atomic
def report(filename='reel-times.jsonl',require_all=True):
    lines=[json.loads(line) for line in (WORK/'logs'/filename).read_text(encoding='utf8').splitlines() if line]
    frames={row['frame']:row for row in lines}
    takes=plans()
    assert frames and min(frames)>=1 and max(frames)<=takes[-1]['end']
    if require_all:assert set(frames)==set(range(1,takes[-1]['end']+1))
    times=[v['wall_s'] for v in frames.values()]
    summary=dict(frames=len(times),frame_seconds=round(sum(v['frame_s'] for v in frames.values()),2),
        batch_seconds=round(sum(times),2),median_seconds=round(stats.median(times),2),
        mean_seconds=round(stats.mean(times),2),p95_seconds=round(sorted(times)[math.ceil(len(times)*.95)-1],2),
        machines=sorted({v['devices']['gpu'] for v in frames.values() if v.get('devices') and v['devices'].get('gpu')}),
        repeated_records=len(lines)-len(times))
    batches={}
    for item in frames.values():
        batches.setdefault(item['log'],[]).append(item)
    summary['batches']=len(batches)
    measure=[]
    for shot in takes:
        rows=[v for v in frames.values() if v['shot']==shot['id']]
        if not rows:continue
        assert all(shot['start']<=v['frame']<=shot['end'] for v in rows)
        costs=[v['wall_s'] for v in rows]
        measure.append(dict(shot=shot['id'],name=shot['name'],first=shot['start'],last=shot['end'],frames=len(rows),
            sample_limit='/'.join(map(str,sorted({v['spp'] for v in rows}))),batch_seconds=round(sum(costs),2),
            median_seconds=round(stats.median(costs),2),mean_seconds=round(stats.mean(costs),2)))
    return summary,measure
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--progress',action='store_true')
    p.add_argument('--log',default='reel-times.jsonl')
    args=p.parse_args()
    report0,takes=report(args.log,not args.progress)
    print(json.dumps(report0,indent=2))
    for t in takes:print(t['shot'],t['frames'],t['name'],t['mean_seconds'])
    if args.progress:sys.exit(0)
    out=WORK/'release'
    out.mkdir(exist_ok=True)
    atomic(out/'timing.json',json.dumps(report0,indent=2))
    with (out/'timing.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(takes[0]));w.writeheader();w.writerows(takes)
