"""Seated-first automatic mode; retain shadow mixed state from initial posture."""
import numpy as np
from native_prayer import Prayer as NativePrayer

class Prayer:
    def __init__(self,mode='sitting',total=4):
        self.primary=self.shadow=None
        self.reset(mode,total)
    def reset(self,mode='sitting',total=4):
        self.close();self.requested=mode;self.total=total;self.active='sitting' if mode=='combined' else mode
        self.primary=NativePrayer(self.active,total)
        self.shadow=NativePrayer('mixed',total) if mode=='combined' else None
        self.initial=[];self.baseline=None;self.votes=0;self.last=None;self.last_count=0
    def update(self,people,faces,now,fresh=True,**kwargs):
        if self.shadow is None:
            r=self.primary.update(people,faces,now,fresh,**kwargs)
        else:
            # No pre-classification motion may establish a completed mixed rakaa.
            self.shadow.adopt_count(0)
            alternate=self.shadow.update(people,faces,now,fresh,**kwargs)
            valid=bool(people) and (self.last is None or now>self.last)
            if self.last is not None and now-self.last>3.:self.votes=0
            if valid:
                self.last=now;b=people[0]['box'];height=b[3]-b[1]
                if self.baseline is None:
                    self.initial.append((b[1],height))
                    if len(self.initial)>=3:self.baseline=np.median(self.initial,axis=0)
                drop=self.baseline is not None and height<=.80*self.baseline[1] and b[1]-self.baseline[0]>=max(4.,.20*self.baseline[1])
                self.votes=self.votes+1 if drop else 0
            else:drop=False;self.votes=0
            if self.votes>=2 and alternate['stage']==3:
                self.shadow.adopt_count(0);self.last_count=0
                self.primary.close();self.primary=self.shadow;self.shadow=None;self.active='mixed'
                # Read refreshed count; do not replay the same evidence as a second vote.
                r=dict(alternate,count=0)
                r['detail']='Combined: mixed detected; starting first rakaa'
            else:
                if drop:
                    r=self.primary.update([],[],now,False,keep_reference=True)
                    r['detail']='Combined: confirming box-height drop (2 fresh frames)'
                else:r=self.primary.update(people,faces,now,fresh,**kwargs)
                self.last_count=r['count']
        if self.requested=='combined':r=dict(r,combined_mode=self.active)
        return r
    def close(self):
        if self.primary is not None:self.primary.close();self.primary=None
        if self.shadow is not None:self.shadow.close();self.shadow=None
