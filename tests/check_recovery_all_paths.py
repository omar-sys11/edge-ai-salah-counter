import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for width,height in ((32,30),(23,20),(46,40)):
 p=Prayer('mixed',2);now=0
 try:
  def hold(y,w=32,h=30,n=12):
   global now
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  hold(22);assert hold(92)['stage']==3
  r=hold(22,width,height)
  assert r['stage']==1 and r['count']==1,('Recovery failed to advance exactly one',width,r)
  r=hold(22,width,height,n=30);assert r['count']==1,r
 finally:p.close()
print('PASS: main and fallback qiyam recovery paths advance one rakaa and holding standing never increments again.')
