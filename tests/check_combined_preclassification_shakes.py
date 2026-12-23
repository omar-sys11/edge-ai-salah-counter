import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from combined_prayer import Prayer
from box_logic import body_box
for false_rakaas in (1,2,4):
 p=Prayer('combined',4);now=0
 try:
  def hold(y,grow=False,n=12):
   global now
   w,h=(35,33) if grow else (32,30)
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  hold(22)
  for _ in range(false_rakaas):
   for y,g in ((7,True),(22,False),(7,True),(22,False),(7,True),(22,False)):
    r=hold(y,g)
   assert r['combined_mode']=='sitting',r
  assert r['count']>=1,('Replay failed to reproduce provisional miscount',r)
  r=hold(100,n=2)
  assert r['combined_mode']=='mixed' and r['stage']==3 and r['count']==0,(false_rakaas,r)
  for y,g in ((85,True),(100,False),(85,True),(100,False)):r=hold(y,g)
  assert r['count']==1,(false_rakaas,r)
  r=hold(22);assert r['count']==1 and r['stage']==1,r
 finally:p.close()
print('PASS:1/2/4 provisional seated rakaas cannot place the first mixed sitting into a later rakaa; first real mixed completion counts exactly once.')
