"""Latest-frame inference worker; GUI/camera remain responsive during CPU stalls."""
import threading,time,json,sys
from collections import deque
from pathlib import Path
import scrfd_detector as d
from box_logic import FaceLock,DropoutGuard
sys.path.insert(0,str(Path(__file__).resolve().parent/'engine'))
from combined_prayer import Prayer
cv2,np=d.cv2,d.np

class InferenceWorker:
 def __init__(self,model,confidence):
  self.model,self.confidence=model,confidence;self.condition=threading.Condition()
  self.pending=self.latest=self.error=None;self.stopped=False
  self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
 def submit(self,item):
  with self.condition:self.pending=item;self.condition.notify()
 def snapshot(self):
  with self.condition:return self.latest,self.error
 def run(self):
  try:
   while True:
    with self.condition:
     self.condition.wait_for(lambda:self.stopped or self.pending is not None)
     if self.stopped:return
     generation,number,stamp,square=self.pending;self.pending=None
    start=time.perf_counter();outputs=self.model.forward(square);ms=(time.perf_counter()-start)*1000
    faces=[]
    for box,score,points in d.decode(outputs,self.confidence):
     x,y,w,h=box;faces.append(dict(box=np.array([x,y-40,w,h]),score=score,landmarks=np.asarray(points)-np.array([0.,40.])))
    with self.condition:self.latest=(generation,number,stamp,time.monotonic(),faces,ms)
  except Exception as error:
   with self.condition:self.error=str(error)
 def close(self):
  with self.condition:self.stopped=True;self.condition.notify()
  self.thread.join(timeout=3)


def run_live(model,args,mode,render,countdown_remaining):
 camera=d.Webcam(args.camera);worker=InferenceWorker(model,args.confidence)
 prayer=Prayer(mode,args.rakaas);guard=DropoutGuard(prayer,grace=2.5,quick_recovery=True);lock=FaceLock()
 intervals=deque(maxlen=12);last_capture=None;camera_grace=2.5;gap_reported=False
 generation=0;number=-1;processed=-1;deadline=None;last_face=None;ms=0.;last_result_time=None
 frame=np.zeros((240,320,3),np.uint8)
 result=prayer.update([],[],time.monotonic(),False)
 inference_times=deque(maxlen=120);gui_times=deque(maxlen=120);last_report=time.monotonic()
 try:
  while True:
   tick=time.monotonic();snapshot,error=camera.snapshot()
   if error:raise RuntimeError(error)
   if snapshot is not None and snapshot[0]!=number:
    number,image=snapshot
    if last_capture is not None:
     intervals.append(tick-last_capture)
     camera_grace=min(5.,max(2.5,3.*float(np.median(intervals))))
    last_capture=tick;guard.grace=camera_grace
    if args.mirror:image=cv2.flip(image,1)
    square=d.letterbox(image);frame=square[40:280]
    worker.submit((generation,number,tick,square))
   measured,error=worker.snapshot()
   if error:raise RuntimeError(error)
   remaining=countdown_remaining(deadline,tick)
   if measured is not None and measured[0]==generation and measured[1]!=processed:
    _,processed,stamp,finished,faces,ms=measured;last_result_time=tick;gap_reported=False;inference_times.append(ms)
    fresh_result=tick-stamp<=.75
    if not remaining:
     deadline=None
     if fresh_result:
      lock.update((processed,tick,faces,ms),tick)
      face=lock.face if lock.seen==tick else None
      result=guard.update(face,tick);last_face=face
     else:
      result=guard.update(None,tick);last_face=None
      result['detail']='Slow inference result discarded | waiting for fresh face'
   if remaining:
    result['detail']='Get into position; counting is paused'
   elif (last_result_time is None or tick-last_result_time>camera_grace) and not gap_reported:
    result=guard.update(None,tick);last_face=None
    result['detail']='Waiting for camera | counting paused';gap_reported=True
   visible=last_face if last_result_time is not None and tick-last_result_time<=camera_grace else guard.held_face(tick)
   # Normal waiting between network frames is not a detector dropout.
   # held_face already marks actual misses amber; overdue results are amber too.
   if visible is not None and last_result_time is not None and tick-last_result_time>camera_grace:
    visible=dict(visible,cached=True)
   cv2.imshow('SCRFD INT8 | BODY BOW ONLY',render(frame,result,visible,ms,mode,remaining))
   key=cv2.waitKey(16)&255
   if key in (27,ord('q')):break
   reset=False
   if key==ord('1'):mode='sitting';reset=True
   if key==ord('3'):mode='mixed';reset=True
   if key==ord('2'):mode='combined';reset=True
   if key in (ord('r'),ord('R')):reset=True
   if key==ord('m'):args.mirror=not args.mirror;reset=True
   if reset:
    generation+=1;processed=-1;number=-1
    prayer.reset(mode,args.rakaas);guard=DropoutGuard(prayer,grace=2.5,quick_recovery=True);lock.reset();last_face=None;last_result_time=None;gap_reported=False
    result=prayer.update([],[],time.monotonic(),False)
    deadline=time.monotonic()+5 if key in (ord('r'),ord('R')) else None
   gui_times.append((time.monotonic()-tick)*1000)
   if tick-last_report>=5:
    data=dict(camera_grace_seconds=camera_grace,camera_interval_seconds=float(np.median(intervals)) if intervals else None,threads=args.threads,inference_median_ms=float(np.median(inference_times)) if inference_times else None,
      inference_max_ms=max(inference_times) if inference_times else None,
      display_cycle_median_ms=float(np.median(gui_times)),display_cycle_max_ms=max(gui_times),
      result_age_seconds=None if last_result_time is None else tick-last_result_time)
    (Path(__file__).resolve().parent/'live_performance.json').write_text(json.dumps(data,indent=2));last_report=tick
 finally:
  worker.close();camera.close();prayer.close();cv2.destroyAllWindows()
