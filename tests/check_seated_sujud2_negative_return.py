import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
p=Prayer('sitting',2);now=0
try:
 def hold(y,w=32,h=30,n=12):
  global now
  for _ in range(n):
   now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
  return r
 base=75
 assert hold(base)['stage']==1
 for rakaa in range(2):
  for bow,returned in ((2,3),(4,5)):
   assert hold(base-18,35,33)['stage']==bow
   assert hold(base)['stage']==returned
  assert hold(base-18,35,33)['stage']==6
  assert hold(base-20,50,48,n=3)['stage']==6
  # Overshot upright top with recovered normal face size, but a large past peak.
  r=hold(base+8,n=2)
  assert r['count']==rakaa+1,('Sujud2 normal-size return locked by historical peak',rakaa,r)
  expected=1 if rakaa==0 else 8
  assert r['stage']==expected,r
  r=hold(base+8,n=20);assert r['count']==rakaa+1 and r['stage']==expected,r
  base+=8
finally:p.close()
print('PASS: two full seated rakaas return from enlarged sujud2 through negative top displacement, increment once and do not lock or double-count.')
