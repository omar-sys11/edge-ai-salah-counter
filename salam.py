"""Any-stage opposite-turn sequence from existing SCRFD landmarks."""
import numpy as np

class SalamDetector:
    def __init__(self):
        self.first=0;self.vote=0;self.samples=0;self.last=None;self.complete=False

    @staticmethod
    def turn(face):
        if face is None or face.get('cached'):return 0
        p=np.asarray(face.get('landmarks',[]),float)
        if p.shape!=(5,2) or not np.isfinite(p).all():return 0
        x,y,w,h=map(float,face['box'])
        if not (np.all(p[:,0]>=x-.2*w) and np.all(p[:,0]<=x+1.2*w)
                and np.all(p[:,1]>=y-.2*h) and np.all(p[:,1]<=y+1.2*h)):return 0
        axis=p[1]-p[0];span=float(np.linalg.norm(axis))
        if span<max(3.,.12*w) or span>.95*w:return 0
        # Make screen-horizontal sign independent of eye ordering and mirroring.
        if axis[0]<0:axis=-axis
        if abs(axis[0])/span<.8:return 0
        axis=axis/span
        eyes=p[:2].mean(axis=0);mouth=p[3:].mean(axis=0)
        eye_offset=float(np.dot(p[2]-eyes,axis)/span)
        mouth_offset=float(np.dot(p[2]-mouth,axis)/span)
        if eye_offset>=.20 and mouth_offset>=.10:return 1
        if eye_offset<=-.20 and mouth_offset<=-.10:return -1
        return 0

    def update(self,result,face,now,max_gap=3.):
        if self.last is not None and now-self.last>max_gap and not self.complete:
            self.first=self.vote=self.samples=0
        turn=self.turn(face)
        if face is not None and not face.get('cached'):
            if self.last is not None and now<=self.last:
                turn=0
            else:
                self.last=now
                if turn and turn==self.vote:self.samples+=1
                else:self.vote=turn;self.samples=1 if turn else 0
                if self.samples>=2:
                    if not self.first:self.first=turn
                    elif turn==-self.first:self.complete=True
        else:self.vote=self.samples=0
        result=dict(result,salam_complete=self.complete,salam_turns=2 if self.complete else int(bool(self.first)))
        if self.complete:
            result['state']='SALAH COMPLETE';result['detail']='Salam detected: both opposite turns confirmed'
        elif self.first:
            result['detail']='First salam turn confirmed | turn to the opposite side'
        elif result['stage']==8:
            result['detail']='Final tashahhud | waiting for salam: turn either side, then the opposite'
        return result
