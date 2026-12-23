import numpy as np
from salam import SalamDetector
class FaceLock:
    """Select one face and retain identity across brief detector dropouts."""
    def __init__(self):self.reset()
    def reset(self):self.face=None;self.seen=None;self.frame=-1
    def update(self,result,now):
        if result is None or result[0]==self.frame:return
        self.frame,stamp,faces,_=result
        if self.seen is not None and now-self.seen>3.:self.face=None;self.seen=None
        if now-stamp>.7:return
        if self.face is None:
            faces=[f for f in faces if f['box'][2]>=10 and f['box'][3]>=12]
            if faces:
                self.face=max(faces,key=lambda f:f['box'][2]*f['box'][3]/(1+abs(f['box'][0]+f['box'][2]/2-160)/80))
                self.seen=stamp
            return
        x,y,w,h=self.face['box'];center=np.array([x+w/2,y+h/2])
        eligible=[]
        for face in faces:
            a,b,c,d=face['box'];distance=np.linalg.norm(np.array([a+c/2,b+d/2])-center)
            if distance<=max(36,2.5*max(w,h)) and .35<=c/w<=2.8 and .3<=d/h<=3:
                eligible.append((distance/max(1,w)-.4*face['score'],face))
        if eligible:
            self.face=min(eligible,key=lambda f:f[0])[1];self.seen=stamp
    def visible(self,now):return self.face if self.seen is not None and 0<=now-self.seen<=.7 else None


def body_box(face):
    x,y,w,h=map(float,face['box'])
    left=max(0.,x-.7*w);right=min(320.,x+1.7*w)
    return dict(box=[left*1.3,52+y*1.3,right*1.3,364.],score=face['score'],face_area=w*h,face_size=[w,h])

class DropoutGuard:
    """Pause on loss; clear pending votes and require three stable fresh returns."""
    def __init__(self,prayer,grace=.8,quick_recovery=False):
        self.prayer,self.grace=prayer,grace
        self.quick_recovery=quick_recovery
        self.last_seen=self.last_face=self.candidate=None
        self.recovering=False;self.samples=0
        self.salam=SalamDetector();self.completed_result=None
    def update(self,face,now):
        if self.completed_result is not None:
            if face is not None:self.last_seen=now;self.last_face=face
            return dict(self.completed_result)
        result=self._update(face,now)
        usable=face if self.last_seen==now and not self.recovering else None
        result=self.salam.update(result,usable,now,max_gap=max(3.,self.grace))
        if result.get('salam_complete'):self.completed_result=dict(result)
        return result
    def _update(self,face,now):
        if face is None:
            self.recovering=True;self.samples=0;self.candidate=None
            brief=self.last_seen is not None and now-self.last_seen<=self.grace
            result=self.prayer.update([],[],now,False,keep_reference=brief)
            result['detail']='Brief face dropout | counting paused' if brief else result['detail']
            return result
        if self.recovering and self.quick_recovery and self.last_seen is not None and now-self.last_seen<=self.grace:
            self.recovering=False;self.samples=0;self.candidate=None
        if self.recovering:
            box=np.asarray(face['box'],float)
            consistent=self.candidate is not None
            if consistent:
                old=self.candidate
                consistent=(np.max(abs(box[:2]-old[:2]))<=max(3.,.12*old[3])
                            and np.all(abs(box[2:]/old[2:]-1)<=.20))
            self.samples=self.samples+1 if consistent else 1
            self.candidate=box.copy()
            if self.samples<3:
                # Missing input explicitly clears the native partial confirmation.
                result=self.prayer.update([],[],now,False,keep_reference=True)
                result['detail']=f'Face returned | stabilizing {self.samples}/3; counting paused'
                return result
            self.recovering=False;self.samples=0;self.candidate=None
        self.last_seen=now;self.last_face=face
        return self.prayer.update([body_box(face)],[],now,False)
    def held_face(self,now):
        if self.last_seen is not None and now-self.last_seen<=self.grace:
            return dict(self.last_face,cached=True)
        return None
