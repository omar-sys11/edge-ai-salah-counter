import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for mode in ('sitting','mixed'):
 p=Prayer(mode,2);now=0
 try:
  def frame(y,w=35,h=33,n=1):
   global now
   for _ in range(n):
    now+=1/30;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':frame(22,32,30,n=12);frame(92,32,30,n=12);base=92;ret=5
  else:frame(75,32,30,n=12);base=75;ret=3
  for offset in (-6,-10,-14):frame(base+offset)
  frame(base-18,50,48,n=2)
  frame(base-8,45,42)
  frame(base+6,45,42)
  frame(base+8,45,42)
  # Even if deep was latched, normal-size face and a35% return must release it.
  r=frame(base+8,32,30,n=3)
  assert r['stage']==ret and r['count']==0,(mode,r)
  r=frame(base+8,32,30,n=10)
  assert 'waiting for upright reference' not in r['detail'],('Post-return settling lock remained',r)
 finally:p.close()
print('PASS: a prior large face-box spike cannot trap a normal-size fast return at an overshot top in either mode.')
