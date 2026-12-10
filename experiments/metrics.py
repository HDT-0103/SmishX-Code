"""Coverage-aware metrics; errors and abstentions NEVER enter confusion matrices."""
import math
import random
from collections import Counter

LABELS = ["legitimate", "spam", "phishing"]


def percentile(values, q):
    if not values:
        return None
    v = sorted(values)
    i = (len(v)-1)*q
    lo = int(i)
    return v[lo] + (v[min(lo+1,len(v)-1)]-v[lo])*(i-lo)


def score(records, *, allow_mock=False):
    seen = set()
    for r in records:
        if r["sample_id"] in seen:
            raise ValueError("duplicate sample IDs in evaluation")
        seen.add(r["sample_id"])
        if r.get("execution_kind", r.get("metadata", {}).get("execution_kind")) != "real_inference" and not allow_mock:
            raise ValueError("mock/unknown records cannot be research metrics")
        if r["status"] not in ("ok", "error", "abstain"):
            raise ValueError("invalid status")
        if r["status"] != "ok" and (r.get("prediction_binary") is not None or r.get("prediction_subtype") is not None):
            raise ValueError("error/abstain record contains prediction")
    ok = [r for r in records if r["status"] == "ok"]
    cm = [[0,0,0] for _ in LABELS]
    tp=fp=tn=fn=0
    for r in ok:
        y, p = r["ground_truth"], r["prediction_subtype"]
        if y not in LABELS or p not in LABELS:
            raise ValueError("unknown label")
        if r["prediction_binary"] != ("legitimate" if p == "legitimate" else "malicious"):
            raise ValueError("inconsistent binary prediction")
        cm[LABELS.index(y)][LABELS.index(p)] += 1
        actual, pred = y != "legitimate", p != "legitimate"
        tp += actual and pred
        fp += not actual and pred
        tn += not actual and not pred
        fn += actual and not pred
    n = len(ok)
    div = lambda a,b: a/b if b else 0.0
    precision, recall = div(tp,tp+fp), div(tp,tp+fn)
    per_class = {}
    for i,label in enumerate(LABELS):
        support = sum(cm[i])
        p, r = div(cm[i][i],sum(row[i] for row in cm)), div(cm[i][i],support)
        per_class[label] = {"support":support, "precision":p, "recall":r, "f1":div(2*p*r,p+r)}
    states = Counter(r["status"] for r in records)
    latencies = [r["latency_ms"] for r in records if r.get("latency_ms") is not None]
    calls = [r.get("metadata",{}).get("llm_calls",0) for r in records]
    events=[e for r in records for e in r.get('metadata',{}).get('calls',[])]
    usages=[e.get('usage',{}) for e in events if e.get('usage')]
    token_usage={k:sum(u[k] for u in usages if isinstance(u.get(k),(int,float)))
                 if any(isinstance(u.get(k),(int,float)) for u in usages) else None
                 for k in ('prompt_tokens','completion_tokens','total_tokens')}
    inference=[r['metadata']['inference_latency_ms'] for r in records if 'inference_latency_ms' in r.get('metadata',{})]
    return {"source":("MOCK TEST" if allow_mock else "MEASURED") if records else "NOT_RUN", "attempted_n":len(records), "success_n":n,
            "failed_n":states['error'], "abstain_n":states['abstain'], "scored_n":n,
            "coverage":div(n,len(records)), "failure_rate":div(states['error'],len(records)),
            "positive_class":"malicious = phishing + spam (spam is NOT synonymous with phishing)",
            "binary": {"accuracy":div(tp+tn,n), "precision":precision, "recall":recall,
                       "f1":div(2*precision*recall,precision+recall), "confusion_matrix":[[tn,fp],[fn,tp]],
                       "order":["legitimate","malicious"]} if n else None,
            "three_class": {"macro_f1":sum(v['f1'] for v in per_class.values())/3,
                            "per_class":per_class, "confusion_matrix":cm, "order":LABELS} if n else None,
            "latency_ms":{"p50":percentile(latencies,.5),"p95":percentile(latencies,.95),
                          "first_sample":latencies[0] if latencies else None,
                          "warm_p50":percentile(latencies[1:],.5)},
            "llm_calls_per_sms":div(sum(calls),len(records)),
            "retries":sum(e.get('attempt',0)>0 for e in events),
            "token_usage":dict(reported_calls=len(usages),**token_usage),
            "context_status_counts":dict(Counter(r.get('context_status','unknown') for r in records)),
            "inference_latency_ms":{"p50":percentile(inference,.5),'p95':percentile(inference,.95)},
            "error_types":dict(Counter(r.get('error_type') for r in records if r['status']=='error')),
            "caveat":"Metrics condition on successful end-to-end outputs; report coverage and selection bias. Missing classes have zero F1."}


def paired_comparison(a, b, seed=42, bootstraps=2000, *, allow_mock=False, comparison_kind='models'):
    if comparison_kind not in ('models','context','spam'):
        raise ValueError('unknown comparison kind')
    for r in a+b:
        kind=r.get('execution_kind',r.get('metadata',{}).get('execution_kind'))
        if kind!='real_inference' and not allow_mock:
            raise ValueError('mock/unknown records cannot be paired research metrics')
    def successful(records):
        if len({r['sample_id'] for r in records}) != len(records):
            raise ValueError("duplicate paired sample IDs")
        return {r['sample_id']:r for r in records if r['status']=='ok'}
    aa,bb=successful(a),successful(b)
    ids=sorted(aa.keys() & bb.keys())
    if not ids:
        return {"status":"NOT_RUN", "paired_success_n":0,'a_attempted_n':len(a),'b_attempted_n':len(b)}
    # Both arms must share dataset/split/selection and non-provider condition.
    for i in ids:
        if aa[i]['ground_truth'] != bb[i]['ground_truth']:
            raise ValueError("paired labels disagree")
        sa=aa[i].get('metadata',{}).get('shared_settings_sha256')
        sb=bb[i].get('metadata',{}).get('shared_settings_sha256')
        if (not allow_mock and (not sa or not sb)) or sa!=sb:
            raise ValueError('paired decoding settings missing or different')
        if comparison_kind!='models':
            if any(aa[i].get(k)!=bb[i].get(k) for k in ('provider','model_id')):
                raise ValueError('ablation must use the same provider/model')
            ma,mb=aa[i].get('metadata',{}),bb[i].get('metadata',{})
            if ma.get('prompt_version')!=mb.get('prompt_version'):
                raise ValueError('ablation prompt versions differ')
            varied='evidence_mode' if comparison_kind=='context' else 'spam_prompt'
            fixed='spam_prompt' if comparison_kind=='context' else 'evidence_mode'
            if ma.get(varied)==mb.get(varied) or ma.get(fixed)!=mb.get(fixed):
                raise ValueError('ablation must vary only its declared condition')
        for key in ('dataset_sha256','selection_sha256','prompt_sha256','evidence_sha256'):
            if (comparison_kind=='context' and key=='evidence_sha256') or (comparison_kind=='spam' and key=='prompt_sha256'):
                continue
            if not allow_mock and (not aa[i].get('metadata',{}).get(key) or not bb[i].get('metadata',{}).get(key)):
                raise ValueError('paired provenance missing: '+key)
            if aa[i].get('metadata',{}).get(key) != bb[i].get('metadata',{}).get(key):
                raise ValueError("paired protocol mismatch: "+key)
    diffs=[]; a_only=b_only=0
    for i in ids:
        x=aa[i]['prediction_binary']==('legitimate' if aa[i]['ground_truth']=='legitimate' else 'malicious')
        y=bb[i]['prediction_binary']==('legitimate' if bb[i]['ground_truth']=='legitimate' else 'malicious')
        diffs.append(int(x)-int(y));a_only+=x and not y;b_only+=y and not x
    rng=random.Random(seed)
    estimates=sorted(sum(rng.choices(diffs,k=len(diffs)))/len(diffs) for _ in range(bootstraps))
    discordant=a_only+b_only
    p=min(1.0,2*sum(math.comb(discordant,k) for k in range(min(a_only,b_only)+1))/2**discordant) if discordant else 1.0
    return {"status":"MOCK TEST" if allow_mock else "MEASURED", "comparison_kind":comparison_kind, "paired_success_n":len(ids),"a_attempted_n":len(a),"b_attempted_n":len(b),
            "accuracy_delta_a_minus_b":sum(diffs)/len(diffs),
            "bootstrap_95_ci":[percentile(estimates,.025),percentile(estimates,.975)],
            "mcnemar_exact_p":p, "discordant_a_only":a_only,"discordant_b_only":b_only,
            "seed":seed,"bootstrap_resamples":bootstraps,
            "caveat":"Exploratory; conditional on paired success, duplicate groups may violate independence; no automatic significance claim."}
