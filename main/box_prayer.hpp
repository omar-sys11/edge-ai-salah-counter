#pragma once
#include "bow_helpers.hpp"
// Box-only prayer state machine. No synthetic landmarks or pose classifiers.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>
#include <vector>
namespace box_prayer {
constexpr double NaN=std::numeric_limits<double>::quiet_NaN();
struct Box {
 double x1=0,y1=0,x2=0,y2=0,score=0;
 double w()const{return x2-x1;} double h()const{return y2-y1;}
 double area()const{return w()*h();} double cx()const{return (x1+x2)/2;}
 double cy()const{return (y1+y2)/2;}
 bool valid()const{return std::isfinite(x1)&&std::isfinite(y1)&&std::isfinite(x2)&&std::isfinite(y2)&&std::isfinite(score)&&w()>1&&h()>1&&score>=.35;}
};
inline double iou(const Box&a,const Box&b){
 double intersection=std::max(0.,std::min(a.x2,b.x2)-std::max(a.x1,b.x1))*std::max(0.,std::min(a.y2,b.y2)-std::max(a.y1,b.y1));
 return intersection/std::max(1.,a.area()+b.area()-intersection);
}
// Threshold copied mathematically from seated::TopAssist::required, expressed
// in detector pixels: same 3%-of-height distance scaling and 2 px floor.
inline double required(const Box&b,int extent=416){
 double area=std::clamp(b.area()/double(extent*extent),1e-9,1.);
 return std::max(8.45,1.25*std::max(2.,.03*std::clamp(std::sqrt(area/.36),1./3.,1.)*b.h()));
}
struct Hold {
 int key=0,n=0;double last=NaN,max_gap=3.;
 void clear(){key=n=0;last=NaN;}
 bool update(int k,double now,int needed=3){
  if(!std::isfinite(now)||!k){clear();return false;}
  if(k!=key||!std::isfinite(last)||now<=last||now-last>max_gap){key=k;n=0;}
  last=now;return ++n>=needed;
 }
};
struct Stable {
 Hold hold;Box first{};double start=NaN;
 void clear(){hold.clear();first={};start=NaN;}
 bool update(const Box&b,double now,double seconds=0,int minimum=3){
  if(!b.valid()){clear();return false;}
  if(!first.valid()||(std::isfinite(hold.last)&&(now<=hold.last||now-hold.last>hold.max_gap))||std::abs(b.cx()-first.cx())>std::max(3.,.04*first.h())||
     std::abs(b.cy()-first.cy())>std::max(3.,.04*first.h())||
     std::abs(b.h()/first.h()-1)>.08||std::abs(b.w()/first.w()-1)>.10){clear();first=b;start=now;}
  bool samples=hold.update(1,now,minimum);
  return samples&&now-start>=seconds-1e-9;
 }
};
enum Mode:uint8_t {SITTING=1,MIXED=3};
enum Stage:uint8_t {WAITING=0,QIYAM=1,RUKU=2,AFTER_RUKU=3,SUJUD1=4,BETWEEN=5,SUJUD2=6,TASHAHUD=7,FINAL=8};
enum Cue:uint8_t {NONE=0,BODY=1,FACE=2};
// Optional alternative body motion measurement. Raw boxes still drive
// person association, standing/seated geometry and face corroboration.
struct StripMotion {
 bool enabled=false,observed=false,rise=false,fall=false;double shift=0;bool learn_ruku=false,keep_reference=false,strong_rise=false;double crown=NaN;bool return_blocked=false,tilt_blocked=false,strong_return=false;
 double delta(double raw)const{return enabled?(observed?shift:0.):raw;}
 bool upward(bool raw)const{return enabled?observed&&rise:raw;}
 bool downward(bool raw)const{return enabled?observed&&fall:raw;}
};
struct Pipeline {
 Mode mode=MIXED;Stage stage=WAITING;uint8_t total=4;uint32_t count=0;
 Box body{},face{},standing{},reference{},face_reference{},entry{},face_body_reference{};
 bow_helpers::SimilarFrames similar_frames;
 bow_helpers::DistanceCycle deep_distance;
 bool confirm_pose(int key,const Box&b,double now){
  if(!similar_frames.same(key,b.y1,b.w(),b.h(),std::max(5.,1.0*threshold)))transition.clear();
  return transition.update(key,now,2);
 }
 bow_helpers::SizeCycle size_cycle,size_return_cycle;
 bool size_return_proven=false;
 bool size_cycle_bow=false,size_cycle_origin=false;
 bool deep_top_inverted=false;double bow_max_area=0;double size_finish_top=NaN,size_finish_area=NaN;
 double live_face_area=NaN,reference_face_area=NaN;
 double live_face_width=NaN,reference_face_width=NaN;
 bool face_enlarged()const{return std::isfinite(live_face_area)&&std::isfinite(reference_face_area)&&live_face_area>=1.06*reference_face_area;}
 Hold transition;Stable stable,idle_stable;bool interrupted=false;Cue active=NONE;
 struct Sample {double time;Box body,face;double area,width;};
 std::deque<Sample> neutral;std::deque<double> recent_top,recent_face;
 double last=NaN,last_seen=NaN,peak=NaN,face_peak=0,body_delta=0,face_delta=0,threshold=0;
 bool fresh_face=true;StripMotion strips;
 bool ruku_learned=false,mixed_ruku_done=false;
 double ruku_margin=0,provisional_seated_top=NaN;
 bool seated_settled=true,rebase_seated=false;
 struct SeatedReference {Box upright{};double trigger=NaN;double first_sujud_top=NaN;int direction=1;};
 std::array<SeatedReference,4> seated_references{};
 int seated_owner=-1;
 Hold standing_recovery;double standing_face_area=NaN,standing_face_width=NaN;
 int bow_direction=1;
 double seated_trigger=NaN;
 double movement_required(const Box&b)const{
  return mode==MIXED&&std::isfinite(seated_trigger)?std::max(8.45,seated_trigger):required(b);
 }
 double return_excursion=0.;
 std::deque<double> return_rows;
 bool return_settling=false;
 Stable return_stable;
 double seated_box_top=NaN;
 double stage_entry_top=NaN,standing_crown=NaN,seated_crown=NaN,seated_span=NaN,standing_candidate=NaN;
 const char*detail="Hold the initial position for 3 frames";
 void reset(Mode m=MIXED,int rakaas=4,double max_gap=3.){
  *this=Pipeline();mode=m;total=uint8_t(rakaas);
  transition.max_gap=stable.hold.max_gap=max_gap;
 }
 void adopt_count(uint32_t value){if(seated_owner==int(count))seated_owner=int(value);count=std::min(value,uint32_t(total));}
 bool bowed()const{return stage==RUKU||stage==SUJUD1||stage==SUJUD2;}
 static double median(std::vector<double> values){std::sort(values.begin(),values.end());return values.empty()?0:values[values.size()/2];}
 void prime(const Box&b,const Box&f){idle_stable.clear();deep_distance.clear();reference_face_area=live_face_area;reference_face_width=live_face_width;reference=b;face_reference=f;face_body_reference=b;peak=b.y1;face_peak=0;active=NONE;transition.clear();neutral.clear();recent_top.clear();recent_face.clear();}
 void remember_quiet(const Box&b,const Box&f,double now){
  if(size_cycle.phase)return; // A candidate size trajectory cannot move its own upright reference.
  deep_distance.clear(); // Quiet baseline observations cannot accumulate an old motion pattern.
  neutral.push_back({now,b,f,live_face_area,live_face_width});while(neutral.size()>8||(!neutral.empty()&&now-neutral.front().time>2))neutral.pop_front();
  if(neutral.size()<3)return;
  std::vector<double>x1,y1,x2,y2,fx1,fy1,fx2,fy2,areas,widths;
  for(const auto&s:neutral){if(std::isfinite(s.area))areas.push_back(s.area);if(std::isfinite(s.width))widths.push_back(s.width);x1.push_back(s.body.x1);y1.push_back(s.body.y1);x2.push_back(s.body.x2);y2.push_back(s.body.y2);
   if(s.face.valid()){fx1.push_back(s.face.x1);fy1.push_back(s.face.y1);fx2.push_back(s.face.x2);fy2.push_back(s.face.y2);}}
  reference={median(x1),median(y1),median(x2),median(y2),b.score};
  if(!areas.empty())reference_face_area=median(areas);
  if(!widths.empty())reference_face_width=median(widths);
  body_delta=strips.delta(reference.y1-b.y1);
  if(fx1.size()>=3){face_reference={median(fx1),median(fy1),median(fx2),median(fy2),.9};face_body_reference=reference;}
 }
 void follow_idle(const Box&b,const Box&f,double now){
  if(bowed()||!reference.valid()||transition.n)return;
  bool settled=idle_stable.update(b,now,0.,2);
  double delta=reference.y1-b.y1;
  bool negative=delta<0;
  bool quiet_positive=!face_enlarged()&&(std::abs(delta)<.8*threshold||settled);
  if(!negative&&!quiet_positive)return;
  if(size_cycle.phase)return; // Preserve the origin of an in-flight extreme-bow trajectory.
  deep_distance.clear();neutral.clear();
  reference.y1+=.5*(b.y1-reference.y1);
  if(std::abs(reference.y1-b.y1)<=.65)reference.y1=b.y1;
  reference.x1+=.5*(b.x1-reference.x1);reference.x2+=.5*(b.x2-reference.x2);
  reference.y2=b.y2;
  if(settled&&!size_cycle.phase){
   reference_face_area=live_face_area;reference_face_width=live_face_width;
   face_reference=f;face_body_reference=reference;
  }
  body_delta=strips.delta(reference.y1-b.y1);
 }
 bool face_matches(const Box&f,const Box&b)const{
  return f.valid()&&b.valid()&&f.cx()>=b.x1-.05*b.w()&&f.cx()<=b.x2+.05*b.w()&&
   f.cy()>=b.y1-.10*b.h()&&f.cy()<=b.y1+.70*b.h()&&f.h()<=.65*b.h();
 }
 // Select the same nearby person rather than the highest-score box each frame.
 bool choose(const std::vector<Box>&people,const std::vector<Box>&faces,Box&b,Box&f){
  double best=-1;
  for(const auto&p:people){if(!p.valid())continue;double value=p.score;
   if(body.valid()){
    double overlap=iou(body,p),distance=std::hypot(p.cx()-body.cx(),p.cy()-body.cy())/std::max(body.h(),p.h());
    if(overlap<.08&&distance>.45)continue;
    value+=2*overlap-distance;
   }else value+=.3*std::sqrt(p.area())/416.;
   if(value>best){best=value;b=p;}
  }
  if(!b.valid())return false;
  best=-1;
  for(const auto&candidate:faces){if(!face_matches(candidate,b))continue;double value=candidate.score;
   if(face.valid())value-=.4*std::hypot(candidate.cx()-face.cx(),candidate.cy()-face.cy())/std::max(1.,b.h());
   if(value>best){best=value;f=candidate;}
  }
  return true;
 }
 void lost(double now){
  deep_distance.clear();idle_stable.clear();
  standing_recovery.clear();
  size_cycle.clear();size_return_cycle.clear();size_return_proven=false;
  transition.clear();stable.clear();interrupted=true;detail="Detection interrupted; waiting for 2 stable frames";
  if(!strips.keep_reference&&std::isfinite(last_seen)&&now-last_seen>transition.max_gap){
   // Preserve completed rakaas, but never carry a partial movement to a new track.
   body=face=standing=reference=face_reference=entry=face_body_reference={};
   if(stage!=FINAL)stage=WAITING;
   ruku_learned=mixed_ruku_done=false;
   standing_crown=seated_crown=seated_span=standing_candidate=NaN;
   active=NONE;detail="Person lost; reacquire starting posture (count retained)";
  }
 }
 double outline_top(const Box&b)const{
  return strips.observed&&std::isfinite(strips.crown)?strips.crown:b.y1;
 }
 void set(Stage next,const Box&b,const Box&f){
  if(mode==MIXED&&next==SUJUD1){
   // Freeze this rakaa's actual sujud1 entry threshold for sujud2.
   seated_trigger=std::max(8.45,threshold);
   if(count<seated_references.size())seated_references[count].trigger=seated_trigger;
  }
  stage=next;deep_top_inverted=false;if(bowed())bow_max_area=live_face_area;size_cycle.clear();size_return_cycle.clear();size_return_proven=false;size_cycle_bow=false;size_cycle_origin=false;stage_entry_top=outline_top(b);transition.clear();stable.clear();similar_frames.clear();
  if(!bowed()){deep_distance.clear();prime(b,f);}
 }
 bool smaller(const Box&b)const{
  if(mode==MIXED&&!strips.enabled)return standing.valid()&&
   b.y1-standing.y1>=std::max(4.,.06*standing.h());
  return standing.valid()&&b.h()<=.85*standing.h()&&b.area()<=.85*standing.area();
 }
 bool rose_since_stage_entry(const Box&b)const{
  // A deep bow can already put the crown at standing height. Standing
  // needs a fresh rise from the accepted posture as well as a height match.
  return !std::isfinite(seated_crown)||stage_entry_top-outline_top(b)>=std::max(4.,.04*standing.h());
 }
 bool standing_again(const Box&b)const{
  return standing.valid()&&b.h()>=.90*standing.h()&&b.area()>=.80*standing.area()&&
   std::abs(b.cx()-standing.cx())<=.25*standing.h()&&
   (!std::isfinite(seated_crown)||b.y1<=standing.y1+.10*standing.h());
 }
 void remember_seated_crown(const Box&b){
  if(strips.observed&&std::isfinite(strips.crown)&&
     (!std::isfinite(seated_crown)||strips.crown>=seated_crown)){
   seated_crown=strips.crown;
   seated_span=b.y2-strips.crown;
  }
 }
 void restore_standing(const Box&b,const Box&f){
  standing_recovery.clear();standing_face_area=live_face_area;standing_face_width=live_face_width;
  mixed_ruku_done=false;seated_trigger=NaN;return_settling=false;return_stable.clear();
  provisional_seated_top=NaN;
  standing=b;
  standing_crown=std::isfinite(strips.crown)?strips.crown:b.y1;
  seated_crown=seated_span=standing_candidate=NaN;
  set(QIYAM,b,f);
 }
 void recover_standing(const Box&b,const Box&f){
  bool incomplete=mode==MIXED&&seated_owner==int(count)&&
    (stage==AFTER_RUKU||stage==SUJUD1||stage==BETWEEN||stage==SUJUD2);
  if(incomplete)count=std::min(count+1,uint32_t(total));
  seated_owner=-1;entry={};interrupted=false;
  if(count>=total){set(FINAL,b,f);detail="Standing recovery: target rakaas reached";}
  else {
   restore_standing(b,f);
   detail=incomplete?"Standing recovery: advanced one rakaa; qiyam ready":"Qiyam restored; completed count retained";
  }
 }
 bool clear_standing_rise(const Box&b)const{
  if(!strips.observed||!std::isfinite(strips.crown)||!standing.valid()||
     !std::isfinite(standing_crown)||!std::isfinite(seated_crown))return false;
  double gap=seated_crown-standing_crown;
  if(gap<std::max(14.,.15*standing.h())||!rose_since_stage_entry(b))return false;
  // Compare to the person's measured sit-to-stand travel. Garment width
  // and an exact match to the first standing box are weak requirements here.
  return seated_crown-strips.crown>=std::max(.63*gap,.17*standing.h())&&
    b.y2-strips.crown>=seated_span+.28*gap&&
    std::abs(b.cx()-standing.cx())<=.34*standing.h();
 }
 bool body_size_stable(const Box&b)const{
  return face_body_reference.valid()&&std::abs(b.h()/face_body_reference.h()-1)<=.10&&
   std::abs(b.w()/face_body_reference.w()-1)<=.10&&std::abs(b.area()/face_body_reference.area()-1)<=.15;
 }
 bool face_upright_proxy(const Box&f)const{
  if(!face_reference.valid()||!f.valid())return false;
  double ratio=(f.h()/f.w())/(face_reference.h()/face_reference.w());
  return ratio>=.75&&ratio<=1.25&&f.h()>=.65*f.w()&&
   std::abs(f.cx()-face_reference.cx())<=std::max(4.,.45*face_reference.w());
 }
 bool face_forward(const Box&b,const Box&f){
  if(!face_reference.valid()||!face_body_reference.valid()||!f.valid()){face_delta=0;return false;}
  // Relative motion rejects camera/body translation. Freeze this baseline until return.
  face_delta=(f.cy()-b.cy())-(face_reference.cy()-face_body_reference.cy());
  // Seated bow entry uses the old viewer's distance-scaled box formula,
  // including its 2 px floor, rather than a separate 35%-of-face-height gate.
  // Mixed mode retains its existing first-change behaviour until evaluated.
  double limit=mode==SITTING?required(reference):std::max({4.,.35*face_reference.h(),.03*reference.h()});
  return body_size_stable(b)&&face_upright_proxy(f)&&face_delta>=limit;
 }
 bool hand_like(const Box&,const Box&f)const{
  // A raised hand can move only the person's top edge. A stationary associated
  // face vetoes that cue; absent face is unknown, never an automatic movement.
  return f.valid()&&face_reference.valid()&&std::abs(f.cy()-face_reference.cy())<std::max(2.,.08*face_reference.h())&&
   std::abs(f.cx()-face_reference.cx())<std::max(2.,.08*face_reference.w());
 }
 bool enter_forward(const Box&b,const Box&f,Stage next,double now){
  body_delta=strips.delta(reference.y1-b.y1);threshold=movement_required(reference);
  bool from_face=false; // No independent face-only counting in this runner.
  bool box_rose=mode!=MIXED||next!=SUJUD2||!strips.enabled||strips.learn_ruku||
    reference.y1-b.y1>=std::max(2.,.4*threshold);
  bool first_position=false;
  if(!strips.enabled&&stage==BETWEEN&&next==SUJUD2&&count<seated_references.size()){
   double first=seated_references[count].first_sujud_top;
   if(std::isfinite(first)){
    double travel=std::abs(reference.y1-first);
    double tolerance=std::max(1.,.15*travel);
    // Image y decreases along the learned sujud movement in this runner.
    // Require departure from upright; matching a pose at rest cannot count.
    int direction=seated_references[count].direction;
    first_position=direction*(first-b.y1)>=-tolerance&&direction*(reference.y1-b.y1)>=std::max(threshold,.15*travel);
   }
  }
  bool from_body=(box_rose&&strips.upward(body_delta>=threshold)||first_position&&body_delta>=threshold)&&!hand_like(b,f)&&face_enlarged();
  bool enlargement_missing=body_delta>=threshold&&!face_enlarged();
  if(!fresh_face&&transition.key==FACE&&!from_body){detail="Confirming face bow; waiting for fresh face inference";return false;}
  int cue=from_face?FACE:from_body?BODY:0;
  // The SAME cue must persist for all three distinct inference results.
  bool corroborated=f.valid()&&face_reference.valid()&&std::abs(f.cy()-face_reference.cy())>=.2*face_reference.h();
  bool strong=cue==FACE?face_delta>=1.5*std::max({4.,.35*face_reference.h(),.03*reference.h()}):cue==BODY&&(strips.strong_rise||(body_delta>=2*threshold&&corroborated));
  if(confirm_pose(cue,b,now)){
   bow_direction=1;
   active=Cue(cue);peak=strips.enabled&&active==BODY?reference.y1-body_delta:b.y1;face_peak=face_delta;recent_top.clear();recent_face.clear();set(next,b,f);
   detail=active==FACE?"Confirmed face-down seated bow":strips.enabled?"Confirmed silhouette bow":"Confirmed box bow";return true;
  }
  detail=cue?(strong?"Confirming movement: 2 similar fresh frames":"Confirming movement: 2 similar fresh frames"):enlargement_missing?"Waiting for face box enlargement (6% area)":"Waiting for confirmed seated movement";
  return false;
 }
 // Experimental Mac path. The first detected bow is part of the prayer,
 // and its return must reach the original crown height before learning ends.
 void crown_ruku(const Box&b,const Box&f,double now){
  body_delta=strips.delta(reference.y1-b.y1);
  if(stage==RUKU){
   bool neutral=strips.observed&&std::abs(body_delta)<=ruku_margin;
   detail="Ruku: return to upright crown height";
   if(transition.update(neutral?1:0,now)){
    ruku_learned=true;
    if(mode==MIXED){mixed_ruku_done=true;set(QIYAM,b,f);detail="Returned from ruku; wait for seated entry";}
    else {set(AFTER_RUKU,b,f);detail="Returned from ruku; wait for first sujud";}
   }
   return;
  }
  int direction=strips.upward(false)?1:mode==MIXED&&strips.downward(false)?2:0;
  detail=direction?"Confirming crown movement for ruku":"Qiyam: bow normally";
  if(transition.update(direction,now)){
   ruku_margin=std::clamp(.25*std::abs(body_delta),.65,2.5);
   active=BODY;set(RUKU,b,f);
   detail="Ruku confirmed by crown motion";
  }
 }
 bool returned(const Box&b,const Box&f,double now){
  bool match=false,strong=false;
  bow_max_area=std::max(bow_max_area,live_face_area);
  bool ordinary_scale=reference_face_area>0&&live_face_area<=1.35*reference_face_area&&
    (!std::isfinite(reference_face_width)||live_face_width<=1.25*reference_face_width);
  bool deep_scale=reference_face_area>0&&bow_max_area>=1.60*reference_face_area;
  if(!size_cycle_origin&&deep_distance.verified&&deep_scale&&!ordinary_scale)deep_top_inverted=true;
  if(!size_cycle_origin&&deep_top_inverted){
   bool upright_top=std::abs(b.y1-reference.y1)<=std::max(2.,.5*threshold);
   bool upright_size=std::isfinite(live_face_area)&&live_face_area>0&&bow_max_area>0&&live_face_area<=.90*bow_max_area;
   double excursion=std::max(0.,reference.y1-peak),reverse=b.y1-peak;
   bool ordinary_return=ordinary_scale&&excursion>=threshold&&reverse+1e-4>=.35*excursion;
   bool upright=(upright_top&&upright_size)||ordinary_return;
   detail=upright?"Confirming upright return from deep bow":"Holding deep bow; need upright top + 10% shrink from peak";
   return confirm_pose(upright?1:0,b,now);
  }
  bool enlarged_negative=reference_face_area>0&&bow_max_area>=1.60*reference_face_area&&b.y1>reference.y1+std::max(2.,.5*threshold);
  if(!size_cycle_origin&&!ordinary_scale&&(enlarged_negative||b.y1>reference.y1+threshold)){
   transition.clear();similar_frames.clear();
   detail="Negative top distance; waiting for increase-then-decrease trajectory";return false;
  }
  if(size_cycle_origin){
   // A tiny arbitrary change must never unlock ordinary top-based return logic.
   double initial_distance=std::abs(size_finish_top-reference.y1);
   double toward=initial_distance-std::abs(b.y1-reference.y1);
   bool near_upright=std::abs(b.y1-reference.y1)<=std::max(2.,.5*threshold);
   bool normal_size=std::isfinite(live_face_area)&&live_face_area>0&&bow_max_area>0&&live_face_area<=.90*bow_max_area;
   bool position_return=std::abs(b.y1-size_finish_top)>=std::max(2.,std::min(.25*threshold,.8*initial_distance))&&
     toward>=std::max(1.,.35*initial_distance)&&near_upright&&normal_size;
   if(size_return_cycle.observe(live_face_area,size_finish_area,b.y1,now,std::max(2.,.4*threshold)))size_return_proven=true;
   bool clear_return=position_return||size_return_proven;
   detail=clear_return?"Confirming extreme-bow return: 2 fresh frames":"Holding extreme bow; waiting for clear return toward upright";
   return confirm_pose(clear_return?1:0,b,now);
  }
  if(active==FACE){
   // Skipped detector passes never add to or break a face confirmation.
   if(!fresh_face){detail="Face return: waiting for fresh face inference";return false;}
   if(!f.valid()){transition.clear();return false;}
   face_forward(b,f);recent_face.push_back(face_delta);if(recent_face.size()>3)recent_face.pop_front();
   if(recent_face.size()>=2)face_peak=std::max(face_peak,median({recent_face.begin(),recent_face.end()}));
   double reverse=face_peak-face_delta,limit=std::max(2.,.15*face_reference.h());
   bool shape=face_upright_proxy(f)&&body_size_stable(b);
   match=shape&&(std::abs(face_delta)<=limit||reverse>=std::max(.20*face_reference.h(),.40*face_peak));
   strong=shape&&reverse>=std::max(.35*face_reference.h(),.60*face_peak);
  }else{
   if(strips.enabled&&!strips.observed){transition.clear();detail="Waiting for usable strip evidence";return false;}
   body_delta=strips.delta(reference.y1-b.y1);
   double top=strips.enabled?reference.y1-body_delta:b.y1;
   recent_top.push_back(top);if(recent_top.size()>3)recent_top.pop_front();
   if(recent_top.size()>=2)peak=std::min(peak,median({recent_top.begin(),recent_top.end()}));
   double margin=std::min(std::max(2.,.01*reference.h()),movement_required(reference)/2);
   double excursion=std::max(0.,reference.y1-peak),reverse=top-peak;
   // Schmitt-style hysteresis: a substantial reversal is sufficient even if
   // the user stops short of their original position. Freeze until committed.
   match=std::abs(body_delta)<=margin||(excursion>=threshold&&reverse+1e-4>=.35*excursion);
   strong=(strips.strong_return && (body_delta<=margin || reverse>=.65*excursion))
       || (reverse>=std::max(2*movement_required(reference),.5*excursion)&&f.valid());
   if(match&&strips.return_blocked){
    transition.clear();detail="Waiting for outline top to confirm return";return false;
   }
  }
  detail=match?(strong?"Confirming return: 2 similar fresh frames":"Confirming return: 2 similar fresh frames"):"Waiting for seated return";
  return confirm_pose(match?1:0,b,now);
 }
 void finish_rakaa(const Box&b,const Box&f){
  ++count;
  set(count>=total?FINAL:mode==MIXED||count%2==0?TASHAHUD:QIYAM,b,f);
  detail=count>=total?"Final tashahhud; target rakaas reached":"Rakaa complete";
 }
 void update(const std::vector<Box>&people,const std::vector<Box>&faces,double now,bool face_fresh=true,StripMotion motion={}){
  rebase_seated=false;
  if(!std::isfinite(now))return;
  strips=motion;
  if(std::isfinite(last)&&(now<=last||now-last>transition.max_gap)){
   // Duplicate/out-of-order timestamps cannot confirm a movement.
   if(now<=last){transition.clear();stable.clear();return;}
   lost(now);
  }
  last=now;Box b,f;
  if(!choose(people,faces,b,f)){lost(now);return;}
  fresh_face=face_fresh;body=b;if(face_fresh)face=f;last_seen=now;body_delta=reference.valid()?reference.y1-b.y1:0;threshold=reference.valid()?movement_required(reference):0;
  if(stage==FINAL){detail="Final tashahhud; target rakaas reached";return;}
  if(reference.valid()&&!size_cycle_origin){
   if(!deep_distance.initialized&&!bowed())deep_distance.observe(0.,threshold,now-.001);
   deep_distance.observe(reference.y1-b.y1,threshold,now);
  }
  // A confirmed seated session may recover by returning to its prior stand.
  // Run before bow-return rules, which may otherwise keep a missed sequence stuck.
  bool recoverable=mode==MIXED&&!strips.enabled&&standing.valid()&&seated_owner==int(count)&&
    (stage==AFTER_RUKU||stage==SUJUD1||stage==BETWEEN||stage==SUJUD2);
  if(recoverable){
   double top_tolerance=std::max(4.,.05*standing.h());
   bool same_position=std::abs(b.y1-standing.y1)<=top_tolerance&&
      std::abs(b.cx()-standing.cx())<=std::max(6.,.15*standing.h());
   bool plausible_size=standing_face_width>0&&standing_face_area>0&&
      live_face_width>=.70*standing_face_width&&live_face_width<=1.40*standing_face_width&&
      live_face_area>=.50*standing_face_area&&live_face_area<=1.80*standing_face_area;
   if(same_position&&plausible_size){
    transition.clear();similar_frames.clear();size_cycle.clear();
    if(standing_recovery.update(1,now,2)){
     recover_standing(b,f);
    }else detail="Confirming standing recovery: 2 fresh frames";
    return;
   }
  }
  standing_recovery.clear();
  bool cycle_eligible=!strips.enabled&&!bowed()&&
   ((mode==SITTING&&(stage==QIYAM||stage==AFTER_RUKU||stage==BETWEEN||stage==TASHAHUD))||
    (mode==MIXED&&((stage==AFTER_RUKU&&seated_settled)||stage==BETWEEN)));
  double cycle_peak=size_cycle.peak;
  bool size_movement=false;
  if(cycle_eligible)size_movement=size_cycle.observe(live_face_area,reference_face_area,b.y1,now,std::max(2.,.4*threshold));
  else size_cycle.clear();
  if(size_movement){
   Stage next=(stage==QIYAM||stage==TASHAHUD)?RUKU:stage==AFTER_RUKU?SUJUD1:SUJUD2;
   bow_direction=b.y1>reference.y1?-1:1;active=BODY;peak=b.y1;
   recent_top.clear();recent_face.clear();
   set(next,b,f);bow_max_area=std::max(bow_max_area,cycle_peak);size_cycle_bow=true;size_cycle_origin=true;size_finish_top=b.y1;size_finish_area=live_face_area;
   detail="Extreme bow confirmed by growth, contraction and stable hold";return;
  }
  const bool direct_stand=mode==MIXED&&stage==SUJUD2&&count+1<total&&(count+1)%2==1;
  if(mode==MIXED&&(stage==TASHAHUD||direct_stand)&&clear_standing_rise(b)){
   // These fresh, coherent crown measurements also establish identity
   // after a short dropout, so do not wait through a second recovery gate.
   double slack=std::max(3.,.05*(seated_crown-standing_crown));
   if(transition.key!=10||std::abs(strips.crown-standing_candidate)>slack){
    transition.clear();standing_candidate=strips.crown;
   }
   if(transition.update(10,now,2)){
    Box upright=b;upright.y1=strips.crown;
    recover_standing(upright,f);
   }else detail="Confirming standing crown (2 frames)";
   return;
  }
  if(transition.key==10){transition.clear();standing_candidate=NaN;}
  if(interrupted){
   if(!stable.update(b,now,0.,2))return;
   interrupted=false;stable.clear();transition.clear();
   // The confirmed movement/reference is retained across a short occlusion.
   detail="Track reacquired; waiting for fresh movement evidence";return;
  }
  if(stage==WAITING){
   if(stable.update(b,now)){restore_standing(b,f);detail=mode==MIXED?"Waiting for smaller stable seated box":"Seated qiyam ready";}
   return;
  }
  if(!bowed()&&reference.valid()&&!face_reference.valid()&&fresh_face&&f.valid()&&transition.n==0){
   face_reference=f;face_body_reference=b;
  }
  if(strips.learn_ruku && ((mode==MIXED && (stage==RUKU || (stage==QIYAM && !mixed_ruku_done))) ||
                         (mode==SITTING && !ruku_learned && (stage==QIYAM || stage==RUKU)))){
   crown_ruku(b,f,now);return;
  }
  if(mode==MIXED&&stage==QIYAM){
   bool fresh_crown=strips.enabled&&!strips.learn_ruku&&strips.observed&&std::isfinite(strips.crown);
   Box seat=b;
   if(fresh_crown)seat.y1=strips.crown;
   const bool box_descended=!strips.enabled||strips.learn_ruku||
     b.y1-standing.y1>=std::max(4.,.06*standing.h());
   if(!box_descended||!seat.valid()||!smaller(seat)){stable.clear();follow_idle(b,f,now);detail="Mixed: waiting for seated box shrink";return;}
   if(fresh_crown||(!strips.enabled?transition.update(11,now,2):stable.update(seat,now,.35,2))){
    // Every rakaa starts a fresh seated session from THIS entry frame.
    seated_owner=int(count);seated_trigger=NaN;
    return_settling=false;return_excursion=0.;return_stable.clear();return_rows.clear();
    recent_top.clear();recent_face.clear();neutral.clear();
    if(count<seated_references.size())seated_references[count]={seat,NaN};
    seated_crown=seated_span=standing_candidate=NaN;
    seated_box_top=b.y1;entry=seat;provisional_seated_top=seat.y1;set(AFTER_RUKU,seat,f);
    seated_settled=!fresh_crown&&strips.enabled;
    if(fresh_crown)stable.update(seat,now);
    remember_seated_crown(b);detail="Watching for first seated change";
   }else detail="Seated box smaller; waiting for it to settle";
   return;
  }
  // A ruku return can briefly resemble a seated bow/return. Recognize
  // the standing height before either seated-direction entry path runs.
  if(mode==MIXED&&!strips.enabled&&standing.valid()&&
     (stage==AFTER_RUKU||stage==SUJUD1||stage==BETWEEN)){
   double tolerance=std::max(4.,.05*standing.h());
   bool back_standing=std::abs(b.y1-standing.y1)<=tolerance&&
     std::abs(b.cx()-standing.cx())<=.25*standing.h();
   if(back_standing){
    if(transition.update(12,now,3)){
     recover_standing(b,f);
    }else detail="Checking return to standing; seated counting paused";
    return;
   }
   if(transition.key==12)transition.clear();
  }
  if(mode==MIXED&&stage==TASHAHUD){
   if(transition.update(standing_again(b)&&rose_since_stage_entry(b)?1:0,now)){
    recover_standing(b,f);
   }else {follow_idle(b,f,now);detail=count%2==0?"Tashahhud; stand to continue":"Seated return; stand to continue";}
   return;
  }
  // A gradual rise can look like the first seated bow before it reaches
  // standing height. Keep the seated interpretation provisional through SUJUD1.
  if(mode==MIXED&&!strips.learn_ruku&&
     (stage==AFTER_RUKU||stage==SUJUD1)&&std::isfinite(provisional_seated_top)){
   double travel=provisional_seated_top-standing.y1;
   double margin=std::max(4.,std::min(.22*travel,.07*standing.h()));
   bool crown_visible=strips.observed&&std::isfinite(strips.crown);
   bool at_standing=travel>margin&&(!strips.enabled||crown_visible||(seated_settled&&standing_again(b)))&&
     std::abs(outline_top(b)-standing.y1)<=margin&&std::abs(b.cx()-standing.cx())<=.25*standing.h()&&
     (stage!=SUJUD1||rose_since_stage_entry(b));
   if(at_standing){
    if(transition.update(8,now,2)){
     recover_standing(b,f);
    }else detail="Confirming return to initial standing height";
    return;
   }
   if(transition.key==8)transition.clear();
  }
  if(mode==MIXED&&stage==AFTER_RUKU){
   if(!strips.enabled||strips.learn_ruku){
    bool standing_return=standing_again(b)&&b.h()<=1.15*standing.h()&&b.w()<=1.30*standing.w()&&
     std::abs(b.y1-standing.y1)<=std::max(3.,.025*standing.h())&&std::abs(b.y2-standing.y2)<=.10*standing.h();
    if(standing_return){
     if(transition.update(8,now)){recover_standing(b,f);}
     else detail="Standing return candidate; suppressing seated count";
     return;
    }
   }
   if(!seated_settled){
    if(!strips.enabled||(strips.observed&&std::isfinite(strips.crown))){
     Box seat=b;if(strips.enabled)seat.y1=strips.crown;
     if(seat.valid()&&seat.y1-entry.y1>=(strips.enabled?required(entry):.5)){
      // Still sitting down. Follow the new lower crown and keep watching
      // for an upward reversal from there.
      seated_box_top=b.y1;entry=seat;provisional_seated_top=seat.y1;prime(seat,f);
      stable.clear();stable.update(seat,now);remember_seated_crown(b);
      rebase_seated=true;detail="Following seated descent";return;
     }
     double slack=std::max(2.,.5*required(entry));
     if(std::abs(seat.y1-entry.y1)<=slack)seated_settled=stable.update(seat,now,strips.enabled?.35:.15,2);
     else stable.clear();
    }else stable.clear();
   }
   // Preserve the old mixed runner's entry ambiguity: first confirmed upward
   // top movement enters sujud; downward return means entry was already bowed.
   body_delta=strips.delta(entry.y1-b.y1);threshold=mode==MIXED&&!strips.enabled?std::max(8.45,.5*required(entry)):required(entry);
   bool ff=false;
   const bool box_rose=!strips.enabled||strips.learn_ruku||
     (std::isfinite(seated_box_top)&&seated_box_top-b.y1>=std::max(2.,.4*threshold));
   int direction=box_rose&&strips.upward(body_delta>=threshold)&&!hand_like(b,f)&&face_enlarged()?1:0;
   if(!fresh_face&&transition.key==3&&!direction){detail="First change: waiting for fresh face inference";return;}
   const bool strong_rise=direction==1&&strips.strong_rise;
   if(confirm_pose(direction,b,now)){
    if(direction!=2||!strips.enabled){bow_direction=direction==2?-1:1;active=direction==3?FACE:BODY;peak=strips.enabled&&active==BODY?reference.y1-body_delta:b.y1;face_peak=face_delta;set(SUJUD1,b,f);detail="First seated sujud confirmed";}
    else {provisional_seated_top=NaN;set(BETWEEN,b,f);remember_seated_crown(b);detail="Confirmed return from first seated sujud";}
   }else {
    detail=strong_rise?"Confirming seated rise: 2 similar fresh frames":direction?"Confirming first seated change (3 frames)":"Seated reference set; wait for FIRST change";
    if(seated_settled&&!direction&&transition.n==0){
     follow_idle(b,f,now);entry=reference;
    }
   }
   return;
  }
  if(direct_stand&&standing_again(b)&&rose_since_stage_entry(b)){
   if(transition.update(7,now)){recover_standing(b,f);}
   return;
  }
  if(bowed()){
   // Reuse stable neutral observations already confirming the return.
   // Do not require a second upright hold after that return commits.
   bool neutral_return=std::abs(b.y1-reference.y1)<=std::max(.5,.75*movement_required(reference));
   bool return_ready=false;
   double completed_excursion=std::max(0.,reference.y1-peak);
   bool halfway_return=completed_excursion>=movement_required(reference)&&b.y1<=reference.y1&&
     reference.y1-b.y1<=.65*completed_excursion+1e-4;
   if(neutral_return||halfway_return)return_ready=return_stable.update(b,now,0.,2);
   else return_stable.clear();
   if(returned(b,f,now)){
    // A transient return overshoot must not become the next bow baseline.
    Box upright=reference, upright_face=face_reference, upright_body=face_body_reference;
    bool overshot_return=b.y1>upright.y1;
    if(overshot_return)return_ready=true;
    return_excursion=std::abs(upright.y1-peak);return_rows.clear();

    if(stage==RUKU)set(AFTER_RUKU,b,f);
    else if(stage==SUJUD1){
     // Preserve the first position; sujud2 uses the captured sujud1 trigger.
     double excursion=std::abs(upright.y1-peak);
     if(count<seated_references.size()){seated_references[count].first_sujud_top=(size_cycle_origin||deep_top_inverted)?NaN:peak;seated_references[count].direction=bow_direction;}
     provisional_seated_top=NaN;set(BETWEEN,b,f);remember_seated_crown(b);
    }
    else finish_rakaa(b,f);
    if(stage!=FINAL){
     reference=upright;face_reference=upright_face;face_body_reference=upright_body;
     if(mode==MIXED&&(stage==BETWEEN||overshot_return||(halfway_return&&return_ready))){
      // A confirmed partial return supplies the next movement reference.
      reference=b;face_reference=f;face_body_reference=b;
      if(stage==BETWEEN&&count<seated_references.size())seated_references[count].upright=b;
      return_ready=true;
     }
     return_settling=!return_ready;
     if(return_ready)return_stable.clear();
     return_stable.hold.max_gap=transition.max_gap;
     detail=return_ready?"Return confirmed; ready for next movement":"Return confirmed; settle upright before next movement";
    }
   }return;
  }
  if(mode==SITTING&&stage==TASHAHUD&&strips.downward(reference.y1<b.y1-required(reference))&&!hand_like(b,f)){
   if(transition.update(9,now)){set(QIYAM,b,f);detail="Seated qiyam confirmed";}return;
  }
  if(return_settling){
   transition.clear();
   double margin=std::max(.5,.5*movement_required(reference));
   bool short_return=b.y1<reference.y1&&reference.y1-b.y1<=.65*return_excursion;
   bool neutral=std::abs(b.y1-reference.y1)<=margin||short_return;
   return_rows.push_back(b.y1);if(return_rows.size()>2)return_rows.pop_front();
   bool locally_still=return_rows.size()==2&&
    *std::max_element(return_rows.begin(),return_rows.end())-*std::min_element(return_rows.begin(),return_rows.end())
      <=std::max(2.,.6*movement_required(reference));
   if(!neutral){return_stable.clear();detail="Return settling; waiting for upright reference";return;}
   if(!return_stable.update(b,now,0.,2)||!locally_still){
    detail="Return settling; hold upright briefly to rearm";return;
   }
   return_settling=false;return_stable.clear();prime(b,f);
   detail="Upright settled; ready for next movement";return;
  }
  Stage next=(stage==QIYAM||stage==TASHAHUD)?RUKU:stage==AFTER_RUKU?SUJUD1:SUJUD2;
  enter_forward(b,f,next,now);
  double face_limit=face_reference.valid()?(mode==SITTING?required(reference):std::max({4.,.35*face_reference.h(),.03*reference.h()})):4.;
  // Follow idle drift continuously; confirmed/pending bow references stay frozen.
  if(!bowed()&&transition.n==0)follow_idle(b,f,now);
  // Learn a missing face reference only during quiet neutral observations;
  // do not adapt it toward a pending slow bow or overwrite it while bowed.
  if(!face_reference.valid()&&f.valid()&&transition.n==0){face_reference=f;face_body_reference=b;}
 }
 const char*state()const{
  if(mode==MIXED){
   switch(stage){case WAITING:return "LEARNING INITIAL BOX";case QIYAM:return "WAITING FOR SEATED ENTRY";
    case AFTER_RUKU:return "SEATED: WAIT FIRST CHANGE";case SUJUD1:return "SUJUD 1";case BETWEEN:return "SITTING BETWEEN SUJUD";
    case SUJUD2:return "SUJUD 2";case TASHAHUD:return count%2==0?"TASHAHHUD":"SEATED RETURN: WAIT STANDING";case FINAL:return "FINAL TASHAHHUD";default:return "WAITING";}
  }
  static const char*names[]={"LEARNING SEATED BOX","QIYAM (SITTING)","SEATED RUKU","RETURNED AFTER RUKU","SUJUD 1","SITTING BETWEEN SUJUD","SUJUD 2","TASHAHHUD","FINAL TASHAHHUD"};
  return names[stage];
 }
};
} // namespace box_prayer
