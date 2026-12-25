"""Count recoverable paths in historical audit outputs, without reading any images."""
import json
from pathlib import Path,PureWindowsPath
import subprocess
from pilot_audit import ROOT,write

F=Path.home()/'Final-Year-Project-PDK'
REV='9fd864159c7498bcad6ecf8bafdcb433a78fbe53'


def summarize():
    data=json.loads(subprocess.check_output(['git','-C',str(F),'show',REV+':runs/audits/model_risk_audit.json']))
    rows=[]
    for name,item in data['datasets'].items():
        links=item['leakage']['exact']+item['leakage']['near']
        train={r[k] for r in links for k in ['a','b'] if 'train' in PureWindowsPath(r[k]).parts}
        assert all(set(r)<= {'a','b','splits','hamming'} for r in links)
        rows.append(dict(dataset=name,reported_overlap_pairs=len(links),
                         distinct_train_paths_in_pairs=len(train),image_hashes_in_pairs=0,
                         field_overlap='unknown'))
    write(ROOT/'historical-coverage.csv',rows)


if __name__=='__main__':
    summarize()
