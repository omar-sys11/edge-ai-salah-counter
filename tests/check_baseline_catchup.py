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
  def hold(y,grow=False,n=1):
   global now
   w,h=(35,33) if grow else (32,30)
   values=[]
   for _ in range(n):
    now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False);values.append(abs(r['body_delta']))
   return r,values
  if mode=='mixed':hold(22,n=12);hold(92,n=12);base=92;stage=3;bow=4;ret=5
  else:hold(75,n=12);base=75;stage=1;bow=2;ret=3
  # A large lower idle position must converge despite exceeding the old adaptation band.
  r,values=hold(base+20,n=12)
  assert r['stage']==stage and abs(r['body_delta'])<.01,(mode,r,values)
  assert all(b<=a+1e-4 for a,b in zip(values,values[1:])),values
  # Coming back from that idle drift must converge too, without enlargement/count.
  r,_=hold(base,n=15);assert r['stage']==stage and abs(r['body_delta'])<.01,r
  r,_=hold(base-18,True,n=12);assert r['stage']==bow,r
  delta=r['body_delta']
  r,_=hold(base-18,True,n=30);assert r['stage']==bow and abs(r['body_delta']-delta)<.01,('Active bow baseline followed motion',r)
  r,_=hold(base,n=12);assert r['stage']==ret and r['count']==0,r
 finally:p.close()
print('PASS: idle negative offsets beyond old gate converge, positive recovery converges, no count during drift and bowed reference remains frozen in both modes.')
