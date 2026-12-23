#pragma once
#include <algorithm>
#include <cmath>
namespace bow_helpers {
struct SizeCycle {
 int phase=0,grows=0,falls=0,holds=0;double last=0,started=0,previous=0,peak=0,top=0;
 void clear(){*this=SizeCycle();}
 bool observe(double area,double baseline,double y,double now,double tolerance){
  if(!(area>0&&baseline>0)){clear();return false;}
  if(last&&(now<=last||now-last>.7||(phase&&now-started>4.)))clear();
  last=now;
  if(!phase){
   if(area>=1.08*baseline){phase=1;started=now;grows=1;peak=area;}
   previous=area;top=y;return false;
  }
  if(phase==1){
   if(area>previous*1.02)++grows;
   peak=std::max(peak,area);
   if(area<previous*.98){
    if(grows>=2&&peak>=baseline*1.20){phase=2;falls=1;holds=0;}
    else {clear();return false;}
   }
  }else{
   if(area<previous*.98){++falls;holds=0;}
   else if(area>previous*1.05){clear();return false;}
   else holds=std::abs(y-top)<=tolerance?holds+1:0;
   if(falls>=2&&area<=peak*.85&&holds>=2){clear();return true;}
  }
  previous=area;top=y;return false;
 }
};
struct DistanceCycle {
 double previous=0,peak=0,last=0;int grows=0,falls=0,negative_samples=0;bool initialized=false,verified=false;
 void clear(){*this=DistanceCycle();}
 bool observe(double distance,double trigger,double now){
  if(!std::isfinite(distance)||!std::isfinite(now)){clear();return false;}
  if(initialized&&(now<=last||now-last>3.))clear();
  double epsilon=std::max(.65,.08*trigger);
  if(!initialized){previous=distance;peak=std::max(0.,distance);last=now;initialized=true;return false;}
  double step=distance-previous;
  if(step>epsilon){++grows;falls=0;peak=std::max(peak,distance);}
  else if(step<-epsilon){if(grows>=2)++falls;else grows=0;}
  negative_samples=distance<=-trigger?negative_samples+1:0;
  if(grows>=2&&falls>=2&&peak>=trigger&&negative_samples>=2)verified=true;
  previous=distance;last=now;return verified;
 }
};
struct SimilarFrames {
 int key=0;double top=0,width=0,height=0;
 void clear(){key=0;}
 bool same(int next,double y,double w,double h,double tolerance){
  bool ok=next&&key==next&&std::abs(y-top)<=tolerance&&
    std::abs(w/width-1)<=.40&&std::abs(h/height-1)<=.40;
  if(!ok){key=next;top=y;width=w;height=h;}
  return ok;
 }
};
} // namespace bow_helpers
