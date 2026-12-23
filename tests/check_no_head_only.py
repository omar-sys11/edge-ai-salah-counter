import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box,DropoutGuard
for mode in ('sitting','mixed'):
 for landmarks in (False,True):
  p=Prayer(mode,2);g=DropoutGuard(p);now=0
  try:
   def hold(y,w=32,h=30,n=12):
    global now
    f=dict(box=[160-w/2,y,w,h],score=.9)
    if landmarks:
     # Compressed, strongly tilted landmarks must neither count nor pause.
     f['landmarks']=[[154,y+6],[166,y+14],[160,y+15],[155,y+19],[165,y+19]]
    for _ in range(n):now+=.1;r=g.update(f,now)
    return r
   if mode=='mixed':hold(22);r=hold(92);base=92;initial=3;bow=4;ret=5
   else:r=hold(75);base=75;initial=1;bow=2;ret=3
   assert r['stage']==initial,r
   for dy in (8,15,25,0,-10,0):
    r=hold(base+dy);assert r['stage']==initial and r['count']==0,(mode,landmarks,r)
   # No landmark-based gate and no backward-lean latch may block a true body cue.
   hold(base,30,28)
   hold(base,32,30)
   r=hold(base-18,35,33);assert r['stage']==bow,(mode,landmarks,r)
   r=hold(base);assert r['stage']==ret,(mode,r)
  finally:p.close()
print('PASS: downward/unchanged-size head motion never advances; tilted or missing landmarks do not block ordinary enlargement-gated body bows in either mode.')
