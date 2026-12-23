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
  def hold(y,grow=False,n=12):
   global now
   w,h=(35,33) if grow else (32,30)
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':hold(22);hold(92);base=92;bow=4;returned=5;nextbow=6
  else:hold(75);base=75;bow=2;returned=3;nextbow=4
  assert hold(base-18,True)['stage']==bow
  assert hold(base,n=2)['stage']==returned
  for offset in (3,6,9,12):
   r=hold(base+offset,n=2)
   assert r['stage']==returned,('Return overshoot became a new bow',mode,r)
  r=hold(base+12,n=10);assert r['stage']==returned and r['count']==0,r
  # A distinct bow from the accepted new neutral position must still work.
  r=hold(base-8,True);assert r['stage']==nextbow,('Guard locked subsequent bow',mode,r)
 finally:p.close()
print('PASS: continued return/lean-back and held overshoot do not create a new bow; a distinct next bow remains available in both modes.')
