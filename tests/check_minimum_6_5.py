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
  if mode=='mixed':hold(22);r=hold(92);base=92;stage=3;bow=4
  else:r=hold(75);base=75;stage=1;bow=2
  assert r['threshold']/1.3>=6.5-1e-5,r
  r=hold(base-6,True);assert r['stage']==stage,('Below minimum counted',r)
  hold(base)
  r=hold(base-8,True);assert r['stage']==bow,('Above minimum rejected',r)
 finally:p.close()
print('PASS: both modes enforce >=6.5 camera-pixel minimum, reject6px and accept8px movements with enlargement.')
