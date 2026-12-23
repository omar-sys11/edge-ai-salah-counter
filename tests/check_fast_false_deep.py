import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for mode in ('sitting','mixed'):
 for fps in (5,10,30):
  for overshoot in (1,3,4.5,6,8,12):
   p=Prayer(mode,2);now=0
   try:
    def frame(y,w=35,h=33,n=1):
     global now
     for _ in range(n):
      now+=1/fps;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
     return r
    if mode=='mixed':frame(22,32,30,n=12);frame(92,32,30,n=12);base=92;bow=4;ret=5
    else:frame(75,32,30,n=12);base=75;bow=2;ret=3
    for offset in (-6,-10,-14,-8,overshoot-2,overshoot):
     r=frame(base+offset)
     assert 'Holding deep bow' not in r['detail'],('Fast return misclassified as deep',mode,fps,overshoot,r)
    r=frame(base+overshoot,n=2)
    assert r['stage']==ret,(mode,fps,overshoot,r)
    r=frame(base+overshoot,32,30,n=12)
    assert r['stage']==ret and r['count']==0,('Return overshoot counted again',r)
   finally:p.close()
print('PASS: fast ordinary bow+shallow return overshoot does not activate deep mode or lock return at5/10/30FPS in both modes; no extra count.')
