"""Visual-only CTC prefix beam hypotheses. No lexicon or language-model score."""
import math
import unicodedata

import numpy as np


def logadd(a, b):
    return float(np.logaddexp(a, b))


def visual_hypotheses(probabilities, characters, count=5, beam_size=8, top_k=5):
    probs = np.asarray(probabilities, dtype=np.float64)
    if probs.ndim != 2 or probs.shape[1] != len(characters)+1 or not np.isfinite(probs).all():
        raise ValueError("Invalid CTC probabilities")
    if np.any(probs < 0) or not np.allclose(probs.sum(axis=-1),1,atol=0.001):
        raise ValueError("CTC rows must be normalized probabilities")
    beams = {(): (0., -math.inf)}
    for row in probs:
        top = np.argsort(row)[-min(top_k,len(row)):]
        ids = [int(i) for i in top if i and row[i] >= 1e-5]
        blank = math.log(max(float(row[0]),1e-30))
        following = {}
        def add(prefix, score, is_blank):
            pb, pn = following.get(prefix, (-math.inf,-math.inf))
            following[prefix] = (logadd(pb,score),pn) if is_blank else (pb,logadd(pn,score))
        for prefix,(pb,pn) in beams.items():
            total = logadd(pb,pn)
            add(prefix,total+blank,True)
            for i in ids:
                score = math.log(max(float(row[i]),1e-30))
                if prefix and prefix[-1] == i:
                    add(prefix,pn+score,False)
                    origin = pb
                else:
                    origin = total
                if origin != -math.inf:
                    add(prefix+(i,),origin+score,False)
        beams = dict(sorted(following.items(),key=lambda item:logadd(*item[1]),reverse=True)[:beam_size])
    candidates=[]
    seen=set()
    best_score=max(logadd(*value) for value in beams.values())
    for prefix,scores in sorted(beams.items(),key=lambda item:logadd(*item[1]),reverse=True):
        if best_score-logadd(*scores)>8:
            continue
        text=unicodedata.normalize("NFC","".join(characters[i-1] for i in prefix).strip())
        if not text or text in seen:
            continue
        seen.add(text)
        candidates.append({"text":text,"ctc_log_probability":round(logadd(*scores),4),"source":"visual_ctc_beam"})
        if len(candidates)>=count:
            break
    return candidates
