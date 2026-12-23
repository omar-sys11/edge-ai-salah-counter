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
  def hold(y,w,h,n=12):
   global now
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  if mode=='mixed':hold(22,64,60);hold(92,64,60);base=92;bow=4;ret=5
  else:hold(75,64,60);base=75;bow=2;ret=3
  hold(base-6,68,64,n=1)
  hold(base-10,68,64,n=1)
  assert hold(base-14,68,64,n=1)['stage']==bow
  assert hold(base-20,90,85,n=3)['stage']==bow
  hold(base-10,88,83,n=1)
  # True inverted deep endpoint, then a long hold: peak must never roll away.
  r=hold(base+7,78,74,n=30);assert r['stage']==bow,r
  # Near-neutral top is insufficient while still at/almost at peak size.
  r=hold(base,90,85,n=3);assert r['stage']==bow,r
  r=hold(base,88,83,n=3);assert r['stage']==bow,r
  # This face is still150% of old upright area: old size gate locked here.
  r=hold(base,78,74,n=2);assert r['stage']==ret,(mode,r)
  assert r['count']==0,r
 finally:p.close()
print('PASS: retained full-bow peak, no return from top alone or <10% contraction, and return at150% old upright area after sufficient peak contraction in both modes.')
