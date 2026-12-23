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
  def hold(y,grow=False,n=15):
   global now
   w,h=(33,31) if grow else (32,30)
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='sitting':
   sequence=[(75,False,1),(65,True,2),(75,False,3),(65,True,4),(75,False,5),(65,True,6),(75,False,1)]
  else:
   sequence=[(22,False,1),(92,False,3),(77,True,4),(92,False,5),(77,True,6),(92,False,7)]
  for y,grow,stage in sequence:
   r=hold(y,grow);assert r['stage']==stage,(mode,r)
  assert r['count']==1,r
 finally:p.close()
print('PASS: full seated/mixed sequences with enlargement count exactly one rakaa; returns require no enlargement.')
