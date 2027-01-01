/* Included in the link engine's bank so serial state stays directly accessible. */
static uint8_t link_detail,link_view=255,link_named,link_asked;
/* A reading counts once two frames agree. A hand lands the return chord's
   buttons a frame or so apart, and a bouncing contact reads released for a
   frame; either would otherwise act on one button alone, and Start starts
   the test. */
static uint8_t link_raw;
static uint8_t link_keys(uint8_t previous) {
 uint8_t raw=joypad(),keys=raw==link_raw?raw:previous;
 link_raw=raw;return keys;
}
const char *burst_text(uint8_t n);
const char *idle_text(uint8_t rate,uint8_t step);
const char *masked_text(uint8_t step);
static void link_body(void) {
 uint8_t y;ui_cover();for(y=UI_TOP;y<=UI_BOTTOM;++y){fill_bkg_rect(0,y,20,1,0);if(running)service();}
 {char count[4]={(char)('1'+page),'/','3',0};ui_frame(UI_BOTTOM,"Link",count);}
 link_named=255;
}
/* The title says whether the readings still move, so that a photo can't pass a
   held or stopped screen off as a live one. The other console fails two seconds
   after this one stops, so a held screen asks for both photos first. */
static void link_title(void) {
 static const char *const titles[]={"Link","Link held","Link stopped"};
 uint8_t state=!running?2u:frozen?1u:0u,end;
 if(state==link_named)return;
 link_named=state;end=3u+strlen(titles[state]);
 ui_text(2,UI_TOP,titles[state]);ui_cell(end-1u,UI_TOP,0);if(end<14u)fill_bkg_rect(end,UI_TOP,14u-end,1,UI_CHROME);
}
/* B does nothing in the setup, so both of its pages say how to leave. */
static void link_setup(void) {
 link_cpu_page=cursor>=ROW_CPU;ui_screen("Link setup",link_cpu_page?"2/2":"1/2");ui_line(UI_DETAIL,"Hold A+B+Sel+Start");
}
/* Both Game Boys on page one show the last shared step the two consoles
   checked and agreed on, so a marker moves only when a step is accepted.
   Sprite 0 is this console and sprite 1 the other. A ring is a step that is
   no longer live: the test stopped, the next step is overdue, or, with the
   other screen empty, no packets come. A cross is a step the check rejected. */
enum { MARK_NONE, MARK_LIVE, MARK_HELD, MARK_LOST, MARK_CROSS, MARK_HIDDEN };
/* Longer than a healthy step takes at any rate. The reply budget would not do:
   a slow setting can run past it on every step with nothing wrong. */
#define MARK_FRAMES 600u
static const uint8_t link_ring[16]={0,0,0x18,0x18,0x24,0x24,0x24,0x24,0x18,0x18,0,0,0,0,0,0};
static uint8_t mark_shown=MARK_HIDDEN;
static uint8_t mark_overdue;
static uint16_t mark_step,mark_drawn,mark_since;
static void link_marks_hide(void) {HIDE_SPRITES;mark_shown=MARK_HIDDEN;}
static void link_marks(void) {
 uint8_t kind,x,y,tile,other;uint16_t step,now=frame_now();
 /* A host waiting for an answer has already moved on to the step it sent. */
 step=simulation.epoch;if(host && waiting)--step;
 if(step!=mark_step || !good){mark_step=step;mark_since=now;mark_overdue=0;}
 else if(running && (uint16_t)(now-mark_since)>MARK_FRAMES)mark_overdue=1;
 if(page || link_detail || !profile || (frozen && mark_shown!=MARK_HIDDEN))return;
 kind=!agreed?MARK_NONE:agreed==2u?MARK_CROSS:lost?MARK_LOST:running && !mark_overdue?MARK_LIVE:MARK_HELD;
 if(kind==mark_shown && step==mark_drawn)return;
 mark_drawn=step;tile=kind==MARK_CROSS?UI_FAIL:kind==MARK_LIVE?UI_LINK_BALL:UI_LINK_RING;
 /* Two pixels a step, bouncing inside the 15 by 10 pixel screens. The test's
    own 2 or 3 pixels a step, scaled to fit, would seldom move the marker. */
 if(kind==MARK_CROSS){x=32;y=86;}
 else{x=(uint8_t)(step%10u);if(x>5u)x=10u-x;x=27u+2u*x;y=(uint8_t)(step%6u);if(y>3u)y=6u-y;y=83u+2u*y;}
 other=kind==MARK_NONE || kind==MARK_LOST?0:x+102u;if(kind==MARK_NONE)x=0;
 /* A VBlank between the two would show them apart for a frame. */
 CRITICAL {
  shadow_OAM[0].y=shadow_OAM[1].y=y;shadow_OAM[0].x=x;shadow_OAM[1].x=other;
  shadow_OAM[0].tile=shadow_OAM[1].tile=tile;
 }
 if(mark_shown==MARK_HIDDEN)SHOW_SPRITES;
 mark_shown=kind;
}
/* The run clock as minutes and seconds. */
static char *link_time(char *out,uint32_t seconds) {
 uint32_t minutes=seconds<=65535UL?(uint16_t)seconds/60u:seconds/60u;
 uint8_t s=(uint8_t)(seconds-minutes*60u);
 out=ui_decimal(out,minutes);*out++=':';*out++='0'+s/10u;*out++='0'+s%10u;*out=0;return out;
}
static void link_when(uint8_t row,const char *label,uint8_t seen,uint32_t seconds) {
 char s[14];
 if(seen)link_time(s,seconds);
 ui_field(row,label,seen?(const char *)s:"None",0);if(running)service();
}
/* Timing's list of the last replies over 75% of the budget, newest first. */
static void link_near(void) {
 char when[14],frames_text[14],*end;uint8_t i,at=near_next;
 if(!near_replies){ui_text(2,UI_FIELD,"None over 75%");return;}
 for(i=0;i!=NEAR_KEPT && i<near_replies;++i){
  at=(at+NEAR_KEPT-1u)%NEAR_KEPT;
  link_time(when,near_sec[at]);end=ui_decimal(frames_text,near_frames[at]);*end++=' ';*end++='f';*end++='r';*end=0;
  ui_field(i,when,frames_text,0);if(running)service();
 }
}
static void link_begin(void) {ui_cover();link_view=255;link_detail=0;mark_step=0xffffu;ui_scene(2,0);}
static const char *const link_rates[]={"Paced","Burst","Full","Custom"};
static const char *const link_preset_names[]={"","Soak","Packets only","Full speed","Busy game"};
static const char *const link_preset_notes[]={"Keep settings","All load / burst","Sustain / paced","Fast wire / 2x CPU","8 lines masked"};
static uint8_t link_seen;
static const bb_keep_t link_keeps[]={KEEP(host),KEEP(profile),KEEP(rate_mode),KEEP(fast),KEEP(double_cpu),KEEP(burst_len),KEEP(idle_step),KEEP(masked_step),{0,0}};
/* Every preset sets each setting but the role, which each console picks. */
static void link_preset(uint8_t preset) {
 if(!preset)return;
 profile=preset==2?0u:4u;rate_mode=preset==2?0u:preset==3?2u:1u;
 fast=double_cpu=preset==3 && _cpu==CGB_TYPE;
 burst_len=4;idle_step=6;masked_step=preset==4?4u:0u;
}
static const char *const link_short_failures[]={"None","CRC","Role","Payload","Sequence","No sync","RX full","TX empty","Hang","State","Barrier","Order"};
static const char *const link_snap_status[]={"Read in turn","At first failure","Settings in use","Rejected bytes"};
static char *link_hex(char *out,uint8_t b) {
 uint8_t i;for(i=0;i!=2;++i){uint8_t d=i?b&15u:b>>4;*out++=(char)(d<10u?'0'+d:'A'-10+d);}
 *out=0;return out;
}
static void link_hex_pair(uint8_t row,const char *label,uint8_t a,uint8_t b) {
 char s[6],*end=link_hex(s,a);*end++=' ';link_hex(end,b);ui_field(row,label,s,0);
}
/* Page one's views 4 to 7: the state latch() kept when the first failure opened. */
static void link_snapshot(void) {
 char s[18],*end;uint8_t r,i;
 if(!failed()){ui_text(2,UI_FIELD,"No failure yet");return;}
 if(link_detail==4){
  link_hex_pair(0,"SB SC",snap_regs[0],snap_regs[1]);if(running)service();
  link_hex_pair(1,"IF IE",snap_regs[2],snap_regs[3]);if(running)service();
  link_hex_pair(2,"KEY1 LY",snap_regs[4],snap_regs[5]);if(running)service();
  ui_field(3,"Code",link_short_failures[first_code],0);
 }else if(link_detail==5){
  ui_value(0,"RX in",snap_wr,0);if(running)service();
  ui_value(1,"RX out",snap_rd,0);if(running)service();
  end=ui_decimal(s,snap_active);*end++=' ';*end++='a';*end++='t';*end++=' ';ui_decimal(end,snap_txpos);ui_field(2,"TX pkt",s,0);if(running)service();
  if(snap_pending==1){s[0]='A';s[1]='c';s[2]='k';s[3]=' ';ui_decimal(s+4,snap_command);}
  ui_field(3,"Pending",snap_pending==1?(const char *)s:snap_pending?"Scene":"None",0);
 }else if(link_detail==6){
  ui_field(0,"Rate",snap_host?link_rates[snap_rate]:"By host",0);if(running)service();
  ui_field(1,"Burst",snap_host?burst_text(snap_burst):"By host",0);if(running)service();
  ui_field(2,"Idle",snap_host?idle_text(snap_rate,snap_idle):"By host",0);if(running)service();
  ui_field(3,"Masked",masked_text(snap_masked),0);
 }else if(!snap_rejected)ui_text(2,UI_FIELD,"No packet rejected");
 else for(r=0;r!=3;++r){
  end=s;for(i=r*6u;i!=r*6u+6u && i!=16u;++i){if(end!=s)*end++=' ';end=link_hex(end,snap_bytes[i]);}
  ui_pad(2,UI_FIELD+2u*r,s,17);if(running)service();
 }
}
/* Rewriting the status costs as much as a reading, so an unchanged one stays.
   Every status is a string constant, so its address identifies it. */
static const char *link_status_shown;
static void link_status(const char *text) {if(text!=link_status_shown){ui_status(text);link_status_shown=text;}}
void draw(void) {
 char value[14];uint16_t ov,un;uint8_t fresh=link_view!=page;
 if(fresh){link_status_shown=0;link_marks_hide();link_body();link_asked=0;link_view=page;ui_scene_redraw();}
 link_title();
 if(running)service();
 if(page==0 && !link_detail){
  /* The cable's squares move over nine columns of the picture's top two rows. */
  if(fresh){ui_scene(2,(uint8_t)good);ui_text(1,13,host?"Host":"Peer");ui_text(14,13,host?"Peer":"Host");}
  else ui_scene_part((uint8_t)good,4,0,9,2);
  if(running)service();
  ui_count(6,8,good,8);
  /* Between the consoles and clear of their names, so that the reason for a
     failure stays in view. Written only when it changes: each redraw takes its
     time from the traffic. */
  if((running && frozen)!=link_asked){
   link_asked=!link_asked;ui_pad(6,10,link_asked?"Photo":"",5);ui_pad(6,12,link_asked?"both":"",5);
  }
  if(running)service();
  link_status(failed()?failures[first_code]:!good && !running?"Stopped":!good?host?"Waiting for peer":"Waiting for host":"Packets accepted");
 }else if(page==0 && link_detail>=4)link_snapshot();
 else if(page==0){
  if(link_detail==1){ui_value(0,"Good",good,0);if(running)service();ui_value(1,"CRC",crc_errors,0);if(running)service();ui_value(2,"Sequence",seq_errors,0);if(running)service();ui_value(3,"Payload",data_errors,0);}
  else if(link_detail==2){CRITICAL{ov=overflow;un=underrun;}ui_value(0,"Gaps",timeouts,0);if(running)service();ui_value(1,"RX full",ov,0);if(running)service();ui_value(2,"TX empty",un,0);if(running)service();ui_value(3,"Fail pkt",first_seq,0);}
  else {link_when(0,"Fail at",failed(),first_sec);ui_value(1,"Exp CRC",first_expected_crc,0);if(running)service();ui_value(2,"Got CRC",first_received_crc,0);if(running)service();ui_value(3,"Exp seq",first_wanted_seq,0);}
 }else if(page==1){
  if(!link_detail){ui_value(0,"Updates",updates,0);if(running)service();ui_value(1,"Scenes",barriers,0);if(running)service();ui_value(2,"Desyncs",state_errors,0);if(running)service();ui_value(3,"Late",deadlines,0);}
  else if(link_detail==1){ui_value(0,"Barriers",barrier_errors,0);if(running)service();ui_value(1,"Skipped",epoch_errors,0);if(running)service();ui_value(2,"Old acks",stale_replies,0);if(running)service();ui_value(3,"Step",simulation.epoch,0);}
  else if(link_detail==2){ui_value(0,"Exp hash",first_wanted_hash,0);if(running)service();ui_value(1,"Got hash",first_got_hash,0);if(running)service();ui_value(2,"Exp step",first_wanted_epoch,0);if(running)service();ui_value(3,"Got step",first_got_epoch,0);}
  else {ui_value(0,"Exp cmd",first_kind,0);if(running)service();ui_value(1,"Got cmd",first_got_kind,0);if(running)service();ui_value(2,"Test err",first_test_mismatch,0);if(running)service();ui_field(3,"Scene",scene_pending?"Loading":waiting?"Wait ack":"Ready",0);}
 }else{
  if(!link_detail){ui_value(0,"Reply fr",max_reply,0);if(running)service();ui_value(1,"Gap fr",max_gap,0);if(running)service();ui_value(2,"Recov fr",max_recovery,0);if(running)service();ui_value(3,"Budget",reply_budget(),0);}
  else if(link_detail==1){link_when(0,"Reply at",max_reply!=0,max_reply_sec);link_when(1,"Gap at",max_gap!=0,max_gap_sec);link_when(2,"Recov at",max_recovery!=0,max_recovery_sec);link_when(3,"Fail at",failed(),first_sec);}
  else if(link_detail==2){ui_value(0,"Over 75%",near_replies,0);if(running)service();ui_value(1,"Late",deadlines,0);if(running)service();link_when(2,"Late at",deadlines!=0,first_late_sec);}
  else if(link_detail==3)link_near();
  else {ui_field(0,"CPU",double_cpu?"Double":"Normal",0);if(running)service();if(host)ui_value(1,"Wire b/s",(fast?262144UL:8192UL)<<double_cpu,0);else ui_field(1,"Wire b/s","By host",0);if(running)service();ui_field(2,"Rate",host?link_rates[rate_mode]:"By host",0);if(running)service();ui_value(3,"Dropouts",dropouts,0);}
 }
 if(running)service();
 if(!page && link_detail>=4)link_status(link_snap_status[link_detail-4u]);
 else if(page==2 && link_detail==3)link_status("Last over 75%");
 else if(page || link_detail)link_status(failed()?failures[first_code]:running && frozen?"Photo both first":!profile && page==1?"Sustain profile":"Hold all 4: exit");
 {char *end=link_time(value,elapsed_seconds);uint8_t x=19u-(uint8_t)(end-value);
  ui_cell(0,UI_DETAIL,0);ui_pad(1,UI_DETAIL,failed()?"Fail":!good && running?"Wait":profile && mark_overdue?"Stalled":elapsed_seconds>=PASS_SECONDS?"Pass":running?"Running":"Stop",x-1u);ui_text(x,UI_DETAIL,value);ui_cell(19,UI_DETAIL,0);
  if(!running && x>12u)ui_text(6,UI_DETAIL,bb_version);}
 if(running)service();
}
static void link_detail_change(uint8_t pressed) {
 if(pressed&(J_A|J_UP|J_DOWN)){
  uint8_t views=page==0?8u:page==2?5u:4u;
  link_detail=(link_detail+((pressed&J_UP)?views-1u:1u))%views;
  link_view=255;draw();
 }
}
