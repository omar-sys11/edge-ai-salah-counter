import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for interrupted_stage in (3,4,5,6):
 p=Prayer('mixed',2);now=0
 try:
  def hold(y,w=32,h=30,n=12):
   global now
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
   return r
  hold(22);r=hold(92);assert r['stage']==3,r
  if interrupted_stage>=4:assert hold(77,35,33)['stage']==4
  if interrupted_stage>=5:assert hold(92)['stage']==5
  if interrupted_stage>=6:assert hold(77,35,33)['stage']==6
  # Large deep endpoint at standing top must not be accepted as a standing person.
  r=hold(22,60,56,n=2);assert r['count']==0,r
  # One matching observation cannot complete recovery; a loss breaks the pair.
  r=hold(23,n=1);assert r['count']==0,r
  now+=.1;p.update([],[],now,False,keep_reference=True)
  r=hold(23,n=1);assert r['count']==0,r
  r=hold(23,n=1);assert r['count']==1 and r['stage']==1,(interrupted_stage,r)
  r=hold(23,n=20);assert r['count']==1 and r['stage']==1,('Standing counted twice',r)
  # New rakaa has its own seated session; recovery stops at target.
  assert hold(105)['stage']==3
  r=hold(23,n=2);assert r['count']==2 and r['stage']==8,r
  r=hold(23,n=20);assert r['count']==2,r
 finally:p.close()
# A normal completion already increments count; then standing must not increment again.
p=Prayer('mixed',2);now=0
try:
 for y,w,h in [(22,32,30),(92,32,30),(77,35,33),(92,32,30),(77,35,33),(92,32,30)]:
  for _ in range(12):
   now+=.1;r=p.update([body_box(dict(box=[144.,y,w,h],score=.9))],[],now,False)
 assert r['count']==1 and r['stage']==7,r
 for _ in range(15):
  now+=.1;r=p.update([body_box(dict(box=[144.,22,32,30],score=.9))],[],now,False)
 assert r['count']==1 and r['stage']==1,r
finally:p.close()
print('PASS: recovery from every incomplete seated stage, two fresh samples, loss resets pair, oversized endpoint rejects, no duplicate standing/completed-rakaa count, independent next-rakaa recovery and target cap.')
