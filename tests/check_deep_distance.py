import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from native_prayer import Prayer
from box_logic import body_box
for mode in ('sitting','mixed'):
 for valid in (False,True):
  p=Prayer(mode,2);now=0
  try:
   def sample(y,w=32,h=30,n=1):
    global now
    for _ in range(n):
     now+=.1;r=p.update([body_box(dict(box=[160-w/2,y,w,h],score=.9))],[],now,False)
    return r
   if mode=='mixed':sample(22,n=12);sample(92,n=12);base=92;bow=4;ret=5
   else:sample(75,n=12);base=75;bow=2;ret=3
   if valid:
    for offset in (-6,-10,-14):r=sample(base+offset,35,33)
    assert r['stage']==bow,r
    for offset in (-10,-4,8,8):r=sample(base+offset,45,42)
    assert 'deep bow' in r['detail'] and r['stage']==bow,('Corroborated distance trajectory did not activate',mode,r)
    # Existing return size contraction remains measured against whole-bow peak.
    r=sample(base,32,30,n=3);assert r['stage']==ret,r
   else:
    sample(base-18,35,33,n=3)
    r=sample(base+8,60,56,n=3)
    assert r['stage']==bow and 'Holding deep bow' not in r['detail'],('Area growth/single distance jump activated deep mode',r)
  finally:p.close()
print('PASS: two increasing/decreasing distance steps plus negative crossing and enlargement corroboration activate deep mode; enlargement or single jumps do not.')
