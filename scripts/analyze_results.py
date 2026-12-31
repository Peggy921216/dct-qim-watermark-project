"""Read recorded measurements and regenerate tables/plots without original images."""
import argparse,csv,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def analyze(csv_path, out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    raw=list(csv.DictReader(Path(csv_path).open(encoding='utf-8-sig')))
    rows=[{k:(v if k in ('image','case') else float(v) if v else None) for k,v in r.items()} for r in raw]
    images=sorted({r['image'] for r in rows});ds=sorted({r['delta'] for r in rows});cases=sorted({r['case'] for r in rows})
    if len({(r['image'],r['delta'],r['case']) for r in rows})!=len(rows):raise ValueError('Duplicate measurement key')
    if len(rows)!=len(images)*len(ds)*len(cases):raise ValueError('Incomplete Cartesian product')
    for r in rows:
        tp,fp,fn,tn=[int(r[k]) for k in ('tp','fp','fn','tn')]
        for key,expected in [('fpr',fp/(fp+tn) if fp+tn else None),('recall',tp/(tp+fn) if tp+fn else None),('f1',2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)]:
            if expected is None:
                if r[key] is not None:raise ValueError(f'Unexpected defined metric {key}')
            elif abs(r[key]-expected)>1e-9:raise ValueError(f'Confusion matrix mismatch {key}')
    avg=lambda rr,k:float(np.mean([r[k] for r in rr if r[k] is not None])) if any(r[k] is not None for r in rr) else None
    quality=[];summary=[]
    for d in ds:
        clean=[r for r in rows if r['delta']==d and r['case']=='clean']
        quality.append(dict(delta=d,psnr=avg(clean,'psnr'),ssim=avg(clean,'ssim'),embed_ms=avg(clean,'embed_ms'),detect_ms=avg(clean,'detect_ms')))
        for case in cases:
            rr=[r for r in rows if r['delta']==d and r['case']==case]
            s=dict(delta=d,case=case,n=len(rr),**{k:avg(rr,k) for k in ('precision','recall','f1','fpr','accuracy','detect_ms')})
            summary.append(s)
    for name,data in [('quality_summary.csv',quality),('case_summary.csv',summary)]:
        with (out/name).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    colors=['#1D4ED8','#0F766E','#D97706']
    fig,ax=plt.subplots(1,2,figsize=(10,3.3))
    for a,k,label in [(ax[0],'psnr','PSNR (dB)'),(ax[1],'ssim','SSIM')]:
        a.plot(ds,[q[k] for q in quality],'-o',color=colors[0]);a.set(xlabel='Quantization step (delta)',ylabel=label,xticks=ds)
        for d,q in zip(ds,quality):a.annotate(f'{q[k]:.3f}',(d,q[k]),xytext=(0,8),textcoords='offset points',ha='center',fontsize=10)
        a.margins(y=.25);a.grid(alpha=.18)
    fig.tight_layout();fig.savefig(out/'quality.png',dpi=180);plt.close(fig)
    lookup={(s['delta'],s['case']):s for s in summary}
    jpeg_cases=['clean','jpeg_q95','jpeg_q85','jpeg_q75']
    vals=np.array([[lookup[(d,c)]['fpr']*100 for c in jpeg_cases] for d in ds])
    fig,ax=plt.subplots(figsize=(7.6,3));im=ax.imshow(vals,cmap='YlOrRd',vmin=0,vmax=max(1,float(vals.max())))
    ax.set(xticks=range(4),xticklabels=['Clean','JPEG 95','JPEG 85','JPEG 75'],yticks=range(3),yticklabels=[f'delta={d:g}' for d in ds])
    for i in range(3):
        for j in range(4):ax.text(j,i,f'{vals[i,j]:.3f}%',ha='center',va='center',color='black')
    fig.colorbar(im,ax=ax,label='Mean block false-positive rate (%)');fig.tight_layout();fig.savefig(out/'jpeg_fpr.png',dpi=180);plt.close(fig)
    groups=['cover_5pct','cover_15pct','paste_5pct','paste_15pct']
    fig,axes=plt.subplots(1,2,figsize=(10,3.5))
    for j,(suffix,title) in enumerate([('','Edits without JPEG'),('_jpeg_q85','Edits followed by JPEG 85')]):
        for d,col in zip(ds,colors):axes[j].plot(range(4),[lookup[(d,c+suffix)]['f1'] for c in groups],'-o',label=f'delta={d:g}',color=col)
        axes[j].set(xticks=range(4),xticklabels=['Cover 5%','Cover 15%','Paste 5%','Paste 15%'],ylabel='Mean block F1',title=title,ylim=(.65,1.01));axes[j].tick_params(axis='x',labelrotation=15);axes[j].grid(alpha=.18)
    axes[0].legend(fontsize=9);fig.tight_layout();fig.savefig(out/'detection.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3.6))
    for d,col in zip(ds,colors):
        rr=[next(r for r in rows if r['image']==im and r['delta']==d and r['case']=='cover_15pct') for im in images]
        ax.plot(range(len(images)),[r['f1'] for r in rr],'-o',label=f'delta={d:g}',color=col)
    ax.set(xticks=range(len(images)),xticklabels=[f'I{i+1:02}' for i in range(len(images))],ylabel='Block F1',xlabel='Image ID (see inventory)',ylim=(.65,1.01));ax.legend(ncol=3);ax.grid(alpha=.18);fig.tight_layout();fig.savefig(out/'per_image.png',dpi=180);plt.close(fig)
    report={'n_rows':len(rows),'images':images,'deltas':ds,'cases':cases,'quality':quality,'summary':summary,
            'block_counts':sorted({int(sum(r[k] for k in ('tp','fp','fn','tn'))) for r in rows}),
            'sha256':hashlib.sha256(Path(csv_path).read_bytes()).hexdigest(),
            'max_fpr':max(r['fpr'] for r in rows),'min_f1':min(r['f1'] for r in rows if r['f1'] is not None),
            'independent_images':len(images),'quality_observations':len(images)*len(ds)}
    (out/'analysis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',default='data/metrics.csv');p.add_argument('--out',default='results/analysis');a=p.parse_args();r=analyze(a.csv,a.out)
    print(f"Validated {r['n_rows']} rows across {len(r['images'])} images; results in {a.out}")
