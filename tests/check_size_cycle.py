import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

import math

from native_prayer import Prayer
from box_logic import body_box
for mode in ['sitting','mixed']:
 p=Prayer(mode,2);now=0
 try:
  def frame(y,ratio=1,n=1):
   global now
   w,h=64*math.sqrt(ratio),60*math.sqrt(ratio)
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':frame(22,n=15);frame(92,n=15);upright=92;start=3;bowed=4;returned=5
  else:frame(75,n=15);upright=75;start=1;bowed=2;returned=3
  # Top stays neutral during growth; final top is lower but below ordinary entry distance.
  for ratio in [1.09,1.16,1.25,1.40]:
   r=frame(upright,ratio);assert r['stage']==start,r
  for ratio in [1.25,1.08,1.0]:r=frame(upright+2,ratio)
  r=frame(upright+2,1,n=2);assert r['stage']==bowed and 'growth, contraction' in r['detail'],r
  r=frame(upright+2,1,n=15);assert r['stage']==bowed,r
  # The old guard permanently unlocked on this5% area change.
  r=frame(upright+3,1.05,n=12);assert r['stage']==bowed,('Jitter falsely ended extreme bow',r)
  r=frame(upright+5,.98,n=12);assert r['stage']==bowed,('Further bending falsely ended bow',r)
  r=frame(upright+2,1.02,n=12);assert r['stage']==bowed,r
  r=frame(upright,1,n=12);assert r['stage']==returned,r
  assert r['count']==0
 finally:p.close()
print('PASS: growth then contraction+hold detects one extreme bow despite lower final top; holding cannot double-count; distinct return required in both modes.')
