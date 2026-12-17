"""Retrospective V4 score refinement and event matching. Inputs: indexed scorable windows."""
import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter1d
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score, average_precision_score, precision_recall_curve


def merge_intervals(intervals, gap):
    merged = []
    for a, b in sorted(intervals):
        if merged and a <= merged[-1][1] + gap:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged

W=19; PROM=151; CAP=2.0; FLOOR=.45; EXPECTED_THRESHOLD=5.900037386

def transform(records, smoothing=True, scaling=True, prominence=True, kind='logit'):
    result={}
    for p,r in records.items():
        prob=r['p']; clipped=np.clip(prob,1e-6,1-1e-6)
        if kind=='probability': result[p]=prob.copy(); continue
        x=np.log(clipped/(1-clipped))
        if smoothing: x=uniform_filter1d(x,W,mode='nearest')
        if scaling:
            q25,q50,q75=np.percentile(x,[25,50,75]); x=(x-q50)/max((q75-q25)/1.349,FLOOR)
        if prominence:
            bg=np.empty_like(x)
            for ix in np.split(np.arange(len(x)),np.flatnonzero(np.diff(r['w'])>1)+1):
                if len(ix): bg[ix]=uniform_filter1d(np.minimum(x[ix],CAP),PROM,mode='nearest')
            x=.5*x+.5*(x-bg)
        assert np.isfinite(x).all(); result[p]=x
    return result

def flatten(records,scores): return np.concatenate([r['y'] for r in records.values()]),np.concatenate([scores[p] for p in records])
def choose_threshold(records,scores):
    y,s=flatten(records,scores); p,r,t=precision_recall_curve(y,s)
    f=2*p[:-1]*r[:-1]/np.maximum(p[:-1]+r[:-1],1e-12)
    return float(t[np.argmax(f)])
def window_metrics(records,scores,t):
    y,s=flatten(records,scores); pred=s>=t; tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(windows=len(y),positive_windows=int(y.sum()),TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp),
      macro_F1=f1_score(y,pred,average='macro'),seizure_F1=f1_score(y,pred,zero_division=0),
      ROC_AUC=roc_auc_score(y,s),AP=average_precision_score(y,s),window_sensitivity=tp/(tp+fn),
      specificity=tn/(tn+fp),window_precision=tp/max(tp+fp,1),accuracy=(tn+tp)/len(y))

def generate_alarms(w, score, threshold, gap, min_duration):
    starts=w[score>=threshold]
    intervals=merge_intervals([(float(a),float(a+4)) for a in starts],gap)
    return [(a,b) for a,b in intervals if b-a>=min_duration]

def match_events(alarms, refs, collar=30.):
    """Historical maximum-cardinality matcher, adapted to per-record interval tuples.

    Source: Untitled0.ipynb, cell 142 (zero-based); inclusive tolerance boundaries.
    Input order resolves ties; no onset-distance optimization is applied.
    """
    adjacency = []
    for start, end in alarms:
        choices = []
        for ei, (onset, offset) in enumerate(refs):
            if end >= float(onset) - collar and start <= float(offset) + collar:
                choices.append(ei)
        adjacency.append(choices)
    event_to_alarm = {}

    def augment(ai, seen):
        for ei in adjacency[ai]:
            if ei in seen:
                continue
            seen.add(ei)
            if ei not in event_to_alarm or augment(event_to_alarm[ei], seen):
                event_to_alarm[ei] = ai
                return True
        return False

    for ai in range(len(alarms)):
        augment(ai, set())
    return [(ai, ei) for ei, ai in event_to_alarm.items()]

def event_metrics(records,scores,t,gap,min_duration,collar=30.,details=False,*,ground_truth,recording_hours):
    tp=fp=ng=na=0; delays=[]; alarm_rows=[]; event_rows=[]
    for p,r in records.items():
        alarms=generate_alarms(r['w'],scores[p],t,gap,min_duration); refs=ground_truth.get(p,[])
        pairs=match_events(alarms,refs,collar); amap=dict(pairs); gmap={j:i for i,j in pairs}
        tp+=len(pairs); fp+=len(alarms)-len(pairs); ng+=len(refs); na+=len(alarms)
        for i,j in pairs: delays.append(alarms[i][0]-refs[j][0])
        if details:
            for i,(a,b) in enumerate(alarms): alarm_rows.append(dict(recording=p,start_s=a,end_s=b,matched=i in amap,reference_onset_s=refs[amap[i]][0] if i in amap else np.nan))
            for j,(a,b) in enumerate(refs): event_rows.append(dict(recording=p,reference_onset_s=a,reference_offset_s=b,detected=j in gmap,alarm_start_s=alarms[gmap[j]][0] if j in gmap else np.nan,signed_onset_difference_s=alarms[gmap[j]][0]-a if j in gmap else np.nan))
    h=sum(recording_hours[p] for p in records); sh=sum(len(r['w']) for r in records.values())/3600
    sens=tp/max(ng,1); z=1.95996398454; n=max(ng,1); center=(sens+z*z/(2*n))/(1+z*z/n); margin=z*np.sqrt(sens*(1-sens)/n+z*z/(4*n*n))/(1+z*z/n)
    out=dict(reference_events=ng,detected=tp,missed=ng-tp,alarms=na,false_alarms=fp,event_sensitivity=sens,event_precision=tp/max(na,1),event_F1=2*tp/max(ng+na,1),full_hours=h,scorable_window_start_hours=sh,FP_per_full_hour=fp/h,FP_per_scorable_window_start_hour=fp/sh,Wilson95_low=max(0.,center-margin),Wilson95_high=min(1.,center+margin),median_signed_onset_s=float(np.median(delays)) if delays else np.nan,mean_signed_onset_s=float(np.mean(delays)) if delays else np.nan,min_signed_onset_s=min(delays) if delays else np.nan,max_signed_onset_s=max(delays) if delays else np.nan)
    return (out,pd.DataFrame(alarm_rows),pd.DataFrame(event_rows)) if details else out
