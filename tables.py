"""Derive publication inputs from the machine-readable outputs without manual transcription."""
from pathlib import Path
import csv,json,statistics,sys
from collections import defaultdict
from metrics import ARMS,VIEWS,CLASSES


def export(report,destination):
    dest=Path(destination)
    dest.mkdir(exist_ok=False)
    records=defaultdict(list)
    def add(table,**values):
        records[table].append(dict(split=report['split'],**values))
    def stats(values):
        if any(v is None for v in values):
            return dict(mean=None,sd=None)
        return dict(mean=statistics.mean(values),sd=statistics.stdev(values))
    seeds=report['seeds']
    for arm in ARMS:
        views=report['arms'][arm]
        paired_n=views['GT']['runs'][0]['overall']['n']
        for view in VIEWS:
            v=views[view]
            for name in ('accuracy','macro_f1'):
                vals=v[name]
                add('summary',arm=arm,view=view,n=paired_n,groups=report['groups'],
                    metric=name,n_seeds=len(seeds),mean=vals['mean'],sd=vals['sd'])
        for j,seed in enumerate(seeds):
            row={k:views[k]['runs'][j] for k in VIEWS}
            if any(v['seed']!=seed or v['overall']['n']!=paired_n for v in row.values()):
                raise ValueError('Cohort or seed mismatch')
            add('by-seed',arm=arm,seed=seed,n=paired_n,
                gt_accuracy=row['GT']['overall']['accuracy'],det_accuracy=row['DET']['overall']['accuracy'],
                gt_macro_f1=row['GT']['overall']['macro_f1'],det_macro_f1=row['DET']['overall']['macro_f1'])
            for band in ['overall',*row['GT']['by_iou']]:
                values={k:(v['overall'] if band=='overall' else v['by_iou'][band]) for k,v in row.items()}
                add('by-iou',arm=arm,seed=seed,band=band,n=values['GT']['n'],
                    gt_accuracy=values['GT']['accuracy'],det_accuracy=values['DET']['accuracy'],
                    gt_macro_f1=values['GT']['macro_f1'],det_macro_f1=values['DET']['macro_f1'])
                for i,c in enumerate(CLASSES):
                    stats_by_view={}
                    for k,v in values.items():
                        m=v['classes'][c]
                        stats_by_view.update({k+'_'+x:m[x] for x in ['precision','recall','f1']})
                        stats_by_view[k+'_rejected']=v['confusion'][i][-1]
                    add('by-material',arm=arm,seed=seed,band=band,label=c,n=values['GT']['classes'][c]['n'],
                        **stats_by_view)
            system=report['system'][arm]
            s=system[seed] if seed in system else system[str(seed)]
            add('rejections',arm=arm,seed=seed,n=s['verified_fp'],rejected=s['rejected_fp'],
                rate=s['rejection_rate'])
            for c,v in s['materials'].items():
                add('ap50',arm=arm,seed=seed,label=c,**v)
    for name,v in report['contrasts'].items():
        ci=v['ci95'] or [None,None]
        add('contrasts',contrast=name,n=paired_n,groups=report['groups'],mean=v['mean'],sd=v['sd'],
            ci_low=ci[0],ci_high=ci[1],invalid=v['invalid'],repeats=report['repeats'],
            **{f'seed_{s}':x for s,x in zip(seeds,v['per_seed'],strict=True)})
    for table,fields,index in [
        ('by-material',['GT_f1','DET_f1','GT_recall','DET_recall','GT_precision','DET_precision'],['arm','band','label','n']),
        ('by-iou',['gt_accuracy','det_accuracy','gt_macro_f1','det_macro_f1'],['arm','band','n']),
        ('ap50',['ap50'],['arm','label','n_gt']),
        ('rejections',['rate'],['arm','n'])]:
        values=defaultdict(list)
        for row in records[table]:
            for field in fields:
                values[tuple(row[k] for k in index),field].append(row[field])
        for (keys,field),vv in values.items():
            if len(vv)!=len(seeds):
                raise ValueError('Inconsistent supports across seeds')
            add(table+'-summary',**dict(zip(index,keys)),metric=field,n_seeds=len(vv),**stats(vv))
    for name,rows in records.items():
        with (dest/(name+'.csv')).open('x',newline='') as f:
            writer=csv.DictWriter(f,list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return records


if __name__=='__main__':
    src=Path(sys.argv[1])
    export(json.loads(src.read_text()),src.parent/'tables')
