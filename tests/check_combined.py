import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from combined_prayer import Prayer
from box_logic import body_box
for preserve_count in (False,True):
 p=Prayer('combined',4);now=0
 try:
  def hold(y,grow=False,n=12):
   global now
   w,h=(35,33) if grow else (32,30)
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  r=hold(75);assert r['combined_mode']=='sitting' and r['stage']==1,r
  # One false low box followed by neutral is insufficient.
  r=hold(96,n=1);assert r['combined_mode']=='sitting',r
  hold(75)
  if preserve_count:
   for y,g in ((60,True),(75,False),(60,True),(75,False),(60,True),(75,False)):
    r=hold(y,g);assert r['combined_mode']=='sitting',r
   assert r['count']==1,r
  r=hold(90,n=4);assert r['combined_mode']=='sitting',('Old smaller drop still switched',r)
  hold(75)
  r=hold(100,n=4);assert r['combined_mode']=='sitting',('Former12-percent drop still switched',r)
  hold(75)
  r=hold(115,n=2);assert r['combined_mode']=='mixed' and r['stage']==3,r
  assert r['count']==0,('Provisional seated count leaked into mixed',r)
  # Shadow standing reference must remain usable for recovery after switching.
  r=hold(75,n=2);assert r['count']==1 and r['stage']==1,r
  r=hold(75);assert r['count']==1 and r['combined_mode']=='mixed',r
  p.reset('combined',4);r=hold(75);assert r['combined_mode']=='sitting' and r['count']==0,r
 finally:p.close()
print('PASS: seated default, single-drop rejection, two-frame mixed switch, provisional-count discard, retained standing recovery, latched mode and reset.')
