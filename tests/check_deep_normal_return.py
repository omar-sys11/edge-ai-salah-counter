import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for mode in ['sitting','mixed']:
 p=Prayer(mode,2);now=0
 try:
  def hold(y,w,h,n=12):
   global now
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':
   hold(22,64,60);assert hold(92,64,60)['stage']==3
   upright=92;bowed=4;returned=5
  else:
   assert hold(75,64,60)['stage']==1;upright=75;bowed=2;returned=3
  assert hold(upright-15,68,64,n=3)['stage']==bowed
  assert hold(upright-20,90,85,n=3)['stage']==bowed
  for offset in [7,6,8,7]:
   r=hold(upright+offset,82,78,n=3)
   assert r['stage']==bowed,(mode,'Deep endpoint or shake caused false return',r)
  assert hold(upright,64,60)['stage']==returned
 finally:p.close()
print('PASS: normal-path deep bows stay bowed through top inversion/shakes in both modes; actual upright return completes them.')
