import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from box_logic import DropoutGuard
class Prayer:
 def __init__(self):self.calls=[]
 def update(self,people,faces,now,unused,**kwargs):
  self.calls.append((people,now,kwargs));return {'detail':'','stage':1}
p=Prayer();g=DropoutGuard(p,grace=2.5,quick_recovery=True)
f=dict(box=[144.,75.,32.,30.],score=.9)
g.update(f,1)
for now in (1.6,2.8,4.,5.2):
 g.update(None,now-.1)
 assert not p.calls[-1][0], 'Missing detection must not vote'
 r=g.update(f,now)
 assert p.calls[-1][0] and 'stabilizing' not in r['detail']
assert g.held_face(6.5)['cached']
assert g.held_face(8.) is None
g.update(None,8.)
r=g.update(f,8.1)
assert not p.calls[-1][0] and 'stabilizing' in r['detail'], 'Long loss must retain recovery gate'
print('PASS: alternating brief misses resume without three-frame lockout; missing frames never vote; long-loss recovery remains gated.')
