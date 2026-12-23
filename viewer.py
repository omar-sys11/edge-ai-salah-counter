"""SCRFD body-bow prayer: no head-only counting or landmark-based counting safeguards."""
import argparse,sys,time,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'engine'))
import scrfd_detector as detector
from box_logic import FaceLock,body_box,DropoutGuard
from combined_prayer import Prayer
cv2,np,torch=detector.cv2,detector.np,detector.torch


def countdown_remaining(deadline,now):
    return 0 if deadline is None else max(0,math.ceil(deadline-now))


def posture_title(result):
    if result.get('salam_complete'):return 'SALAH COMPLETE'
    stage=result['stage']
    if stage in (0,1):return 'QIYAM'
    if stage==2:return 'RUKU'
    if stage==3:return 'QIYAM' if result['mode']=='SITTING' else 'SITTING'
    if stage==7 and result['mode']=='MIXED' and result['count']%2:return 'SITTING - STAND NEXT'
    return {4:'SUJUD 1',5:'SITTING',6:'SUJUD 2',7:'TASHAHHUD',8:'FINAL TASHAHHUD'}.get(stage,'QIYAM')


def render(frame,result,face,ms,mode,countdown=0):
    if mode=='combined':mode='combined / '+result.get('combined_mode','sitting')
    image=frame.copy()
    if face is not None:
        x,y,w,h=face['box'];a=tuple(np.rint([x,y]).astype(int));b=tuple(np.rint([x+w,y+h]).astype(int))
        cv2.rectangle(image,a,b,(0,180,255) if face.get("cached") else (60,230,80),1)
        points=np.asarray(face.get('landmarks',[]),dtype=float)
        if points.shape==(5,2):
            for point in points:
                if np.isfinite(point).all() and 0<=point[0]<image.shape[1] and 0<=point[1]<image.shape[0]:
                    center=tuple(np.rint(point).astype(int))
                    cv2.circle(image,center,2,(0,0,0),-1,cv2.LINE_AA)
                    cv2.circle(image,center,1,(0,180,255) if face.get('cached') else (255,255,0),-1,cv2.LINE_AA)
    image=cv2.resize(image,(640,480))
    banner=np.full((242,640,3),24,np.uint8)
    title='ENTER SALAH' if countdown else posture_title(result)
    subtitle=f'Beginning count in: {countdown}' if countdown else f'Rakaas: {result["count"]}/{result["target"]}'
    for label,y,scale,color in [(title,51,1.45,(80,235,120)),(subtitle,94,.85,(240,240,240))]:
        width=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,scale,2)[0][0]
        scale*=min(1,610/max(1,width))
        width=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,scale,2)[0][0]
        cv2.putText(banner,label,((640-width)//2,y),cv2.FONT_HERSHEY_SIMPLEX,scale,color,2,cv2.LINE_AA)
    lines=[f'SCRFD INT8 BODY BOW ONLY | {mode.upper()} | {ms:.0f}ms Mac reference',
           f'{result["state"]} | rakaas {result["count"]}/{result["target"]}',result['detail'],
           f'Top change {result["body_delta"]/1.3:+.1f}px | trigger {result["threshold"]/1.3:.1f}px | confirm {result["confirmation"]}',
           '1 seated | 2 combined | 3 mixed | R reset | M mirror+reset | Q quit']
    for i,line in enumerate(lines):
        scale=.48;width=cv2.getTextSize(line,cv2.FONT_HERSHEY_SIMPLEX,scale,1)[0][0]
        scale*=min(1,620/max(1,width));cv2.putText(banner,line,(10,135+i*23),cv2.FONT_HERSHEY_SIMPLEX,scale,(230,230,230),1,cv2.LINE_AA)
    return np.vstack((banner,image))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--camera',type=int,default=0);ap.add_argument('--mode',choices=['sitting','seated','mixed','combined'],default='sitting')
    ap.add_argument('--rakaas',type=int,choices=[2,3,4],default=4);ap.add_argument('--confidence',type=float,default=.5)
    ap.add_argument('--mirror',action=argparse.BooleanOptionalAction,default=True);ap.add_argument('--threads',type=int,default=1)
    ap.add_argument('--self-test',action='store_true');ap.add_argument('--output',type=Path)
    args=ap.parse_args();mode='sitting' if args.mode=='seated' else args.mode
    cv2.setNumThreads(1);cv2.ipp.setUseIPP(False);torch.set_num_threads(args.threads)
    print('Loading SCRFD INT8; checking model reference...',flush=True);model=detector.Detector();model.self_test()
    if not args.self_test:
        from async_live import run_live
        run_live(model,args,mode,render,countdown_remaining)
        return
    prayer=Prayer(mode,args.rakaas);lock=FaceLock();guard=DropoutGuard(prayer);camera=None
    try:
        if not args.self_test:camera=detector.Webcam(args.camera)
        number=-1;countdown_deadline=None
        while True:
            if args.self_test:
                rgb=np.frombuffer((HERE/'main/qvga_rgb.bin').read_bytes(),np.uint8).reshape(240,320,3)
                frame=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR);index=0
            else:
                snapshot,error=camera.snapshot()
                if error:raise RuntimeError(error)
                if snapshot is None or snapshot[0]==number:
                    if cv2.waitKey(10)&255 in (27,ord('q')):break
                    continue
                index,frame=snapshot
                if args.mirror:frame=cv2.flip(frame,1)
            number=index;square=detector.letterbox(frame)
            start=time.perf_counter();outputs=model.forward(square);ms=(time.perf_counter()-start)*1000
            now=time.monotonic();faces=[]
            for box,score,points in detector.decode(outputs,args.confidence):
                x,y,w,h=box;faces.append(dict(box=np.array([x,y-40,w,h]),score=score,landmarks=np.asarray(points)-np.array([0.,40.])))
            lock.update((number,now,faces,ms),now)
            # Only an associated detection from THIS inference may move the counter.
            fresh=lock.face is not None and lock.seen==now
            face=lock.face if fresh else None
            remaining=countdown_remaining(countdown_deadline,now)
            if remaining:
                # Countdown frames cannot establish a reference or vote.
                result=prayer.update([],[],now,False)
                result['detail']='Get into position; counting is paused'
            else:
                countdown_deadline=None
                result=guard.update(face,now)
            display_face=face if face is not None else guard.held_face(now)
            if args.self_test:
                for i in range(1,12):result=prayer.update([body_box(face)] if face is not None else [],[],now+i*.1,False)
                print(json.dumps(result,indent=2),flush=True)
                if args.output:cv2.imwrite(str(args.output),render(square[40:280],result,display_face,ms,mode))
                break
            cv2.imshow('SCRFD INT8 | BODY BOW ONLY',render(square[40:280],result,display_face,ms,mode,remaining))
            key=cv2.waitKey(1)&255
            if key in (27,ord('q')):break
            reset=False
            if key==ord('1'):mode='sitting';reset=True
            if key==ord('3'):mode='mixed';reset=True
            if key==ord('2'):mode='combined';reset=True
            if key in (ord('r'),ord('R')):reset=True
            if key==ord('m'):args.mirror=not args.mirror;reset=True
            if reset:
                prayer.reset(mode,args.rakaas);lock.reset();guard=DropoutGuard(prayer)
                countdown_deadline=time.monotonic()+5 if key in (ord('r'),ord('R')) else None
    finally:
        prayer.close()
        if camera is not None:camera.close()
        cv2.destroyAllWindows()
if __name__=='__main__':main()
