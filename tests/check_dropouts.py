import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import DropoutGuard
p=Prayer('sitting',2);g=DropoutGuard(p)
f=dict(box=[144.,75.,32.,30.],score=.9)
try:
 for i in range(15):r=g.update(f,1+i*.1)
 assert r['stage']==1
 r=g.update(None,2.5);assert r['stage']==1 and r['count']==0
 assert g.held_face(2.5)['cached']
 for now in [2.6,2.7]:
  r=g.update(f,now);assert 'stabilizing' in r['detail'];assert r['confirmation']==0
 for i in range(8):r=g.update(f,2.8+i*.1)
 assert r['stage']==1 and r['count']==0
 for i in range(40):r=g.update(None,4+i*.1)
 assert r['stage']==0 and r['count']==0
 assert g.held_face(8) is None
 print('PASS: brief dropout preserves stage; fresh return is gated; long loss resets partial state; cached overlay expires.')
finally:p.close()
