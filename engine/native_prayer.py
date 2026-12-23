"""Thin ctypes bridge to the exact box_prayer.hpp used in the P4 firmware."""
from pathlib import Path
import ctypes as c,struct,subprocess
import os
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
FORMAT=struct.Struct('<4sBBBBIIfff96s')
SITTING=('LEARNING SEATED BOX','QIYAM (SITTING)','SEATED RUKU','RETURNED AFTER RUKU','SUJUD 1','SITTING BETWEEN SUJUD','SUJUD 2','TASHAHHUD','FINAL TASHAHHUD')
MIXED=('LEARNING INITIAL BOX','WAITING FOR SEATED ENTRY','RUKU','SEATED: WAIT FIRST CHANGE','SUJUD 1','SITTING BETWEEN SUJUD','SUJUD 2','TASHAHHUD','FINAL TASHAHHUD')
class Prayer:
    def __init__(self,mode='mixed',total=4,*,max_gap=3.):
        self.max_gap=max_gap
        self.library_mode=mode
        include=HERE.parent/'main/seated_original' if mode=='sitting' else HERE.parent/'main'
        library_name='box_prayer_seated_original' if mode=='sitting' else 'box_prayer'
        if sys.platform=='darwin':
            suffix,flags='.dylib',['-dynamiclib']
        elif sys.platform.startswith('linux'):
            suffix,flags='.so',['-shared','-fPIC']
        elif sys.platform=='win32':
            suffix,flags='.dll',['-shared','-Wl,--export-all-symbols']
        else:
            raise RuntimeError(f'Unsupported host platform: {sys.platform}')
        lib=HERE/(library_name+suffix)
        sources=[HERE/'box_prayer_bridge.cpp',include/'box_prayer.hpp',include/'wire.hpp',HERE.parent/'main/bow_helpers.hpp']
        if not lib.exists() or any(s.stat().st_mtime>lib.stat().st_mtime for s in sources):
            compiler=os.environ.get('CXX', 'g++' if sys.platform=='win32' else 'clang++')
            subprocess.run([compiler,'-std=c++17','-O2',*flags,'-I',str(include),str(sources[0]),'-o',str(lib)],check=True)
        self.lib=c.CDLL(str(lib));self.lib.prayer_create.restype=c.c_void_p
        self.lib.prayer_reset.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_double]
        self.lib.prayer_seed_upright.argtypes=[c.c_void_p,c.c_void_p]
        self.lib.prayer_destroy.argtypes=[c.c_void_p]
        self.lib.prayer_update.argtypes=[c.c_void_p,c.c_void_p,c.c_int,c.c_void_p,c.c_int,c.c_double,c.c_int,c.c_void_p]
        self.lib.prayer_update_strips.argtypes=[c.c_void_p,c.c_void_p,c.c_int,c.c_void_p,c.c_int,c.c_double,c.c_int,c.c_int,c.c_double,c.c_double,c.c_void_p]
        self.lib.prayer_set_face_area.argtypes=[c.c_void_p,c.c_double]
        self.lib.prayer_set_face_size.argtypes=[c.c_void_p,c.c_double,c.c_double]
        self.lib.prayer_adopt_count.argtypes=[c.c_void_p,c.c_uint32]
        self.handle=self.lib.prayer_create();self.reset(mode,total)
    def reset(self,mode='mixed',total=4):
        if mode!=self.library_mode:
            gap=self.max_gap;self.close();self.__init__(mode,total,max_gap=gap);return
        if self.lib.prayer_reset(self.handle,{'sitting':1,'mixed':3}[mode],total,self.max_gap):raise ValueError('Invalid prayer settings')
    def adopt_count(self,count):
        if self.lib.prayer_adopt_count(self.handle,count):raise RuntimeError("Count transfer failed")
    def seed_upright(self,box):
        upright=np.asarray(box,dtype=np.float32)
        return self.lib.prayer_seed_upright(self.handle,upright.ctypes.data)==0
    def update(self,people,faces,now,fresh=True,*,strips=None,learn_ruku=False,keep_reference=False,strong_rise=False,crown=None,return_blocked=False,tilt_blocked=False,strong_return=False):
        def array(items):return np.ascontiguousarray([list(x['box'])+[x['score']] for x in items],dtype=np.float32).reshape(-1,5)
        if people and 'face_size' in people[0]:self.lib.prayer_set_face_size(self.handle,*people[0]['face_size'])
        elif people and 'face_area' in people[0]:self.lib.prayer_set_face_area(self.handle,float(people[0]['face_area']))
        p,f=array(people),array(faces);out=(c.c_uint8*124)()
        args=(self.handle,p.ctypes.data,len(p),f.ctypes.data,len(f),now,int(fresh))
        if strips is None and not (learn_ruku or keep_reference or tilt_blocked):
            error=self.lib.prayer_update(*args,out)
        else:
            observed,rise,fall,shift=strips or (False,False,False,0.)
            flags=int(observed)+2*int(rise)+4*int(fall)+8*int(learn_ruku)+16*int(keep_reference)+32*int(strong_rise)+64*int(return_blocked)+128*int(tilt_blocked)+256*int(strong_return)
            error=self.lib.prayer_update_strips(*args,flags,shift,float("nan") if crown is None else crown,out)
        if error:raise RuntimeError('Prayer bridge rejected frame')
        magic,mode,stage,total,flags,count,confirmation,bd,fd,threshold,detail=FORMAT.unpack(bytes(out))
        if magic!=b'BP01':raise RuntimeError('Prayer bridge protocol mismatch')
        state=(SITTING if mode==1 else MIXED)[stage]
        detail=detail.split(b'\0',1)[0].decode()
        if learn_ruku and mode==3 and stage==1 and detail.startswith(('Qiyam:', 'Confirming crown')):
            state='QIYAM'
        if mode==3 and stage==7 and count%2:state='SEATED RETURN: WAIT STANDING'
        return dict(mode='SITTING' if mode==1 else 'MIXED',stage=stage,state=state,count=count,target=total,confirmation=confirmation,
                    body_delta=bd,face_delta=fd,threshold=threshold,detail=detail,face_fresh=bool(flags&8),face_active=bool(flags&4),rebase_seated=bool(flags&16))
    def close(self):
        if self.handle:self.lib.prayer_destroy(self.handle);self.handle=None
