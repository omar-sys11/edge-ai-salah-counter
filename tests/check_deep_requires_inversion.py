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
  def sample(y,w,h,n=1):
   global now
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':sample(22,64,60,12);sample(92,64,60,12);base=92;bow=4;ret=5
  else:sample(75,64,60,12);base=75;bow=2;ret=3
  assert sample(base-18,68,64,3)['stage']==bow
  r=sample(base-20,90,85,6)
  assert r['stage']==bow and 'deep bow' not in r['detail'],('Enlargement alone enabled deep guard',r)
  # A genuine ordinary return, still above baseline and still enlarged.
  r=sample(base-4,82,78,2)
  assert r['stage']==ret,('Ordinary return blocked before negative top displacement',r)
 finally:p.close()
print('PASS: large enlargement without negative top displacement does not enable deep-bow return gate or block ordinary return in either mode.')
