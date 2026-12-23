import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
p=Prayer('mixed',2);now=0
try:
 def hold(y,grow=False,n=12):
  global now
  w,h=(35,33) if grow else (32,30)
  for _ in range(n):
   now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
  return r
 hold(22)
 for rakaa,base,depth in ((0,92,18),(1,110,30)):
  r=hold(base);assert r['stage']==3,(rakaa,r)
  trigger1=r['threshold']
  r=hold(base-depth,True);assert r['stage']==4,r
  assert abs(r['threshold']-trigger1)<1e-4,r
  r=hold(base);assert r['stage']==5,r
  trigger2=r['threshold']
  assert abs(trigger2-trigger1)<1e-4,('Triggers differ',rakaa,trigger1,trigger2)
  r=hold(base-3,True);assert r['stage']==5,('Below-threshold sujud2 counted',r)
  hold(base)
  # The first bow was much deeper: sujud2 only needs the same entry threshold.
  r=hold(base-7,True);assert r['stage']==6,('Sujud2 required first-bow excursion',rakaa,r)
  r=hold(base);assert r['count']==rakaa+1,r
  if rakaa==0:r=hold(22);assert r['stage']==1,r
 print('PASS: independently seated rakaas use identical sujud1/2 triggers despite different bow depths; subthreshold motion rejects and equal-threshold entry works.')
finally:p.close()
