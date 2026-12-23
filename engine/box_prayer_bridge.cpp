#include "box_prayer.hpp"
#include "wire.hpp"
#include <cstring>
extern "C" {
int prayer_set_face_area(void*p,double area){
 if(!p||!std::isfinite(area)||area<=0)return -1;
 static_cast<box_prayer::Pipeline*>(p)->live_face_area=area;return 0;
}
int prayer_set_face_size(void*p,double width,double height){
 if(!p||!std::isfinite(width)||!std::isfinite(height)||width<=0||height<=0)return -1;
 auto&x=*static_cast<box_prayer::Pipeline*>(p);x.live_face_width=width;x.live_face_area=width*height;return 0;
}
int prayer_adopt_count(void*p,uint32_t count){if(!p)return -1;static_cast<box_prayer::Pipeline*>(p)->adopt_count(count);return 0;}
void* prayer_create(){return new box_prayer::Pipeline();}
void prayer_destroy(void*p){delete static_cast<box_prayer::Pipeline*>(p);}
int prayer_reset(void*p,int mode,int total,double max_gap){
 if(!p||(mode!=1&&mode!=3)||total<2||total>4||!std::isfinite(max_gap)||max_gap<=0)return -1;
 static_cast<box_prayer::Pipeline*>(p)->reset(box_prayer::Mode(mode),total,max_gap);return 0;
}
int prayer_seed_upright(void*p,const float*box){
 if(!p||!box)return -1;
 auto&x=*static_cast<box_prayer::Pipeline*>(p);
 box_prayer::Box b={box[0],box[1],box[2],box[3],1.};
 if(x.stage!=box_prayer::WAITING||!b.valid())return -1;
 x.body=x.standing=b;x.prime(b,{});x.stage=box_prayer::QIYAM;
 x.interrupted=false;x.stable.clear();
 return 0;
}
int prayer_update_strips(void*p,const float*persons,int np,const float*faces,int nf,double now,int fresh,int flags,double shift,double crown,uint8_t*out){
 if(!p||!out||np<0||np>10||nf<0||nf>10)return -1;
 std::vector<box_prayer::Box> body,face;
 auto read=[](const float*src,int n,auto&dst){for(int i=0;i<n;i++){const float*b=src+i*5;dst.push_back({b[0],b[1],b[2],b[3],b[4]});}};
 read(persons,np,body);read(faces,nf,face);auto&x=*static_cast<box_prayer::Pipeline*>(p);
 if(flags>=0&&!std::isfinite(shift))return -1;
 x.update(body,face,now,fresh!=0,{flags>=0,bool(flags&1),bool(flags&2),bool(flags&4),shift,flags>=0&&bool(flags&8),flags>=0&&bool(flags&16),flags>=0&&bool(flags&32),crown,flags>=0&&bool(flags&64),flags>=0&&bool(flags&128),flags>=0&&bool(flags&256)});
 std::memset(out,0,124);std::memcpy(out,"BP01",4);out[4]=x.mode;out[5]=x.stage;out[6]=x.total;
 out[7]=(x.stage==box_prayer::FINAL?1:0)|(x.interrupted?2:0)|(x.active==box_prayer::FACE?4:0)|(fresh?8:0)|(x.rebase_seated?16:0);
 wire::put32(out+8,x.count);wire::put32(out+12,x.transition.n);
 wire::putfloat(out+16,x.body_delta);wire::putfloat(out+20,x.face_delta);wire::putfloat(out+24,x.threshold);
 std::strncpy((char*)out+28,x.detail,95);return 0;
}
int prayer_update(void*p,const float*persons,int np,const float*faces,int nf,double now,int fresh,uint8_t*out){
 return prayer_update_strips(p,persons,np,faces,nf,now,fresh,-1,0,box_prayer::NaN,out);
}

}
