"""Recompute saved predictions and counts; do not overwrite original measurements."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from watermark_project import detect,block_truth,scores

def check(results):
    results=Path(results); settings=json.loads((results/'settings.json').read_text())
    csv_path=results/'metrics.csv';rows=list(csv.DictReader(csv_path.open(encoding='utf-8-sig')))
    issues=[];keys=set()
    for i,r in enumerate(rows,1):
        try:
            key=(r['image'],float(r['delta']),r['case'])
            if key in keys:raise ValueError('duplicate row key')
            keys.add(key)
            folder=results/f"{r['image']}_d{float(r['delta']):g}"
            read=lambda name:np.array(Image.open(folder/name).convert('L'))
            received=read(r['case']+'_received.png')
            pixel_truth=read(r['case']+'_truth.png')>0
            stored_prediction=read(r['case']+'_prediction.png')>0
            if received.shape!=pixel_truth.shape:raise ValueError('truth shape mismatch')
            pred,_=detect(received,float(r['delta']),settings['seed'],settings['min_mismatches'])
            expanded=pred.repeat(8,0).repeat(8,1)
            if not np.array_equal(expanded,stored_prediction):raise ValueError('saved prediction mismatch')
            actual=scores(block_truth(pixel_truth),pred)
            for name,value in actual.items():
                expected=float(r[name]) if r[name] else None
                if value is None:
                    if expected is not None:raise ValueError(f'{name}: expected undefined')
                elif expected is None or abs(value-expected)>1e-9:raise ValueError(f'{name}: CSV mismatch')
            if abs(float(pixel_truth.mean())-float(r['actual_edited_fraction']))>1e-9:raise ValueError('edited fraction mismatch')
        except Exception as e:issues.append({'row':i,'image':r['image'],'case':r['case'],'error':str(e)})
    n_images=len({r['image'] for r in rows});n_deltas=len({r['delta'] for r in rows});n_cases=len({r['case'] for r in rows})
    if len(rows)!=n_images*n_deltas*n_cases:issues.append({'error':'incomplete Cartesian product'})
    return {'checked_rows':len(rows),'images':n_images,'deltas':n_deltas,'cases':n_cases,'seed':settings['seed'],'issue_count':len(issues),'issues':issues,'csv_sha256':hashlib.sha256(csv_path.read_bytes()).hexdigest()}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',type=Path,default=ROOT/'results_real');p.add_argument('--out',type=Path,default=ROOT/'verification/local_validation.json');a=p.parse_args()
    report=check(a.results);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f"Checked {report['checked_rows']} rows; issues={report['issue_count']}; report={a.out}")
    raise SystemExit(1 if report['issue_count'] else 0)
