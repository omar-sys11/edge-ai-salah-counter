import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from check_salam import face,result
from salam import SalamDetector
from box_logic import DropoutGuard
for stage in range(9):
 for first in (-1,1):
  d=SalamDetector()
  for i,side in enumerate((first,first,-first,-first)):
   r=d.update(result('MIXED',stage),face(side),1+i*.2)
  assert r['salam_complete'],(stage,r)
class Counter:
 def __init__(self):self.calls=0
 def update(self,*args,**kwargs):
  self.calls+=1;return dict(stage=1,mode='SITTING',count=self.calls,target=100,state='QIYAM',detail='')
p=Counter();g=DropoutGuard(p)
for i,side in enumerate((1,1,-1,-1)):r=g.update(face(side),1+i*.2)
assert r['salam_complete']
count=r['count'];calls=p.calls
for i in range(10):r=g.update(face(0),2+i*.2)
assert r['count']==count and p.calls==calls,'Counting continued after salam'
print('PASS: salam ends at every stage in either order; completion freezes native counting until reset.')
