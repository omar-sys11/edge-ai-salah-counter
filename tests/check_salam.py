import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

import numpy as np
from salam import SalamDetector
from box_logic import DropoutGuard

def face(sign=0,shift=0,scale=1):
 points=np.array([[150,80],[170,80],[160+sign*8,92],[153,105],[167,105]],float)
 points=(points+np.array([shift,0]))*scale
 return dict(box=np.array([140+shift,65,40,50])*scale,score=.9,landmarks=points)

def result(mode,stage=8):return dict(stage=stage,mode=mode,count=2,target=2,state='FINAL',detail='')
for mode in ('SITTING','MIXED'):
 for first in (-1,1):
  d=SalamDetector();now=0
  def feed(f,stage=8):
   global now
   now+=.2;return d.update(result(mode,stage),f,now)
  for _ in range(3):r=feed(face(0,shift=40,scale=.7))
  assert not r['salam_turns'],'Whole-face translation/scale counted'
  r=feed(face(first));assert r['salam_turns']==0
  r=feed(None);r=feed(face(first));assert r['salam_turns']==0,'Missing frame supplied confirmation'
  r=feed(face(first));assert r['salam_turns']==1
  for _ in range(3):r=feed(face(first))
  assert not r['salam_complete'],'Same side counted twice'
  r=feed(face(-first));assert not r['salam_complete']
  r=feed(face(-first));assert r['salam_complete'] and r['count']==2
  r=feed(None);assert r['salam_complete']
  d=SalamDetector();r=feed(face(0),1);assert not r.get('salam_complete'),'New detector retained completion'
# Integration: the common guard decorates final results in both modes.
class FinalPrayer:
 def __init__(self,mode):self.mode=mode
 def update(self,*args,**kwargs):return result(self.mode)
for mode in ('SITTING','MIXED'):
 g=DropoutGuard(FinalPrayer(mode))
 for i,side in enumerate((1,1,-1,-1)):r=g.update(face(side),1+i*.2)
 assert r['salam_complete'],r
print('PASS: both modes/either order, any-stage activation, two fresh frames per side, no same-side repeats, loss/reset handling, translation/scale rejection and guard integration.')
