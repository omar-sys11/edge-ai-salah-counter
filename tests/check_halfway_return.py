import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for mode in ('sitting','mixed'):
 for depth in (8.,20.):
  p=Prayer(mode,2);now=0
  try:
   def hold(y,grow=False,n=12):
    global now
    w,h=(35,33) if grow else (32,30)
    for _ in range(n):
     now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
    return r
   if mode=='mixed':hold(22);hold(92);upright=92.;stages=((4,5),(6,7))
   else:hold(75);upright=75.;stages=((2,3),(4,5),(6,1))
   for bow,returned in stages:
    endpoint=upright-depth
    r=hold(endpoint,True);assert r['stage']==bow,r
    r=hold(endpoint+.25*depth,n=3);assert r['stage']==bow,('25% return counted',r)
    midpoint=endpoint+.35*depth
    r=hold(midpoint,n=1);assert r['stage']==bow,('One-frame return counted',r)
    r=hold(midpoint,n=1);assert r['stage']==returned,('35% return rejected',mode,depth,r)
    r=hold(midpoint);assert r['stage']==returned,('Holding partial return double-counted',r)
    assert 'waiting for upright reference' not in r['detail'],r
    upright=midpoint
   assert r['count']==1,r
  finally:p.close()
print('PASS:8/20px bows in both modes reject25% reversal, confirm35% in two fresh frames, rearm from the partial position and complete a rakaa without double counts.')
