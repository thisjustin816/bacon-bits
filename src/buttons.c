#pragma bank 7
#include "bb.h"
#include <string.h>
#include "button_data.h"
extern const unsigned char bb_font[];
uint32_t button_presses[8],button_short[8],button_gaps[8];
uint16_t button_held[8],button_longest[8],button_released[8];
uint32_t button_diagonal[4],button_opposites;
uint16_t button_diagonal_hold[4],button_diagonal_peak[4];
uint8_t button_diagonal_view;
static const uint8_t diagonal_bits[]={5,6,9,10};
static const char *const diagonal_names[]={"Up right","Up left","Dn right","Dn left"};
uint8_t button_page,button_pick,button_threshold=1,button_units,button_peak;
static const char *const names[8]={"Right","Left","Up","Down","A","B","Select","Start"};
static uint8_t drawn_directions=255;
static uint8_t updates[32][3];
static void live_dpad(uint8_t held) {
 const uint8_t *map=button_maps[held&15u],*old;
 uint8_t x,y,count=0,i;uint16_t n=0;
 if(drawn_directions==255){set_bkg_data(UI_ART,37,button_tiles);old=0;}
 else old=button_maps[drawn_directions];
 if(!old)set_bkg_tiles(1,6,18,8,map);
 else for(y=6;y<14;++y)for(x=1;x<19;++x){
  if(old[n]!=map[n]){updates[count][0]=x;updates[count][1]=y;updates[count++][2]=map[n];}
  ++n;
 }
 if(count){vsync();for(i=0;i<count;++i)set_bkg_tile_xy(updates[i][0],updates[i][1],updates[i][2]);}
 drawn_directions=held&15u;
}
static uint8_t drawn_faces;
/* Redraws only the buttons that changed, so a press costs few VRAM writes. The
   D-pad's first draw covers this area, so on a fresh page this runs after it. */
static void live_faces(uint8_t held,uint8_t fresh) {
 uint8_t changed=held^drawn_faces;
 if(fresh){set_bkg_data(UI_FACES,sizeof(face_tiles)/16u,face_tiles);ui_text(13,11,"Select");ui_text(13,13,"Start");changed=0xf0;}
 if(changed&J_A)set_bkg_tiles(15,6,3,3,(held&J_A)?face_a_down:face_a_up);
 if(changed&J_B)set_bkg_tiles(11,7,3,3,(held&J_B)?face_b_down:face_b_up);
 if(changed&J_SELECT)set_bkg_tiles(10,11,3,1,(held&J_SELECT)?pill_down:pill_up);
 if(changed&J_START)set_bkg_tiles(10,13,3,1,(held&J_START)?pill_down:pill_up);
 drawn_faces=held;
}
static uint8_t initialized;
static const char *const presets[]={"","Button check","Short events","Hold timing","Diagonals"};
/* The return dialog opens without A, B, Select or Start too: Up twice, Down
   twice, then Left, Right, Left, Right. */
#define WAY_OUT "or U U D D L R L R"
static const char *const hints[]={"Select: next page","Start: zero counts","Hold A+B+Sel+Start",WAY_OUT};
static uint8_t hint_phase;
static uint16_t hint_at;
static const char *const notes[]={"Keep counters","Live button states","1 frame threshold","Hold milliseconds","D-pad corners"};
static void clear_counts(void) {
 uint8_t i;button_opposites=0;memset(button_diagonal,0,sizeof(button_diagonal));memset(button_diagonal_hold,0,sizeof(button_diagonal_hold));memset(button_diagonal_peak,0,sizeof(button_diagonal_peak));memset(button_presses,0,sizeof(button_presses));memset(button_short,0,sizeof(button_short));memset(button_gaps,0,sizeof(button_gaps));
 memset(button_longest,0,sizeof(button_longest));memset(button_held,0,sizeof(button_held));for(i=0;i<8;++i)button_released[i]=65535;button_peak=0;
}
static void screen(void) {
 drawn_directions=255;hint_phase=0;hint_at=bb_frame();
 ui_screen(button_page==3?"Diagonals":"Buttons",button_page==0?"1/4":button_page==1?"2/4":button_page==2?"3/4":"4/4");
 if(button_page==0)ui_status("Hold all 4: exit");
 if(button_page==1 || button_page==2)ui_line(UI_DETAIL,hints[0]);
}
/* The live page names its two ways out in turn. The count and timing pages have a free line under the box. It shows the first hint when the page opens and
   moves to the next every 128 frames, drawn only on the middle frame of the timing page's 16-frame refresh
   cycle. The refresh pass has almost no slack before the next VBlank, so the redraw stays clear of it. The live
   page keeps Start for testing, and Diagonals uses the line for a reading. */
static void hint(uint16_t now) {
 if((uint16_t)(now-hint_at)<128u)return;
 hint_phase=(hint_phase+1u)&3u;hint_at=now;
 if(button_page)ui_line(UI_DETAIL,hints[hint_phase]);else ui_status((hint_phase&1u)?"UUDDLRLR: exit":"Hold all 4: exit");
}
/* A dialog hides how long it stayed open, so no button counts as just released when it closes. */
static void dialog_closed(void) {uint8_t i;for(i=0;i<8;++i)button_released[i]=65535;}
static void show(uint8_t held) {
 uint8_t i,n=0;uint32_t corner_value;char str[20],*end;
 if(button_page==0){
  i=drawn_directions==255;live_dpad(held);live_faces(held,i);
  for(i=0;i<8;++i)if(held&(1u<<i))++n;
  for(i=0;i<4;++i)ui_cell((i&1u)?2:8,(i&2u)?13:7,(held&15u)==diagonal_bits[i]?UI_PASS:UI_EMPTY);
  ui_cell(0,UI_DETAIL,0);ui_pad(1,UI_DETAIL,"Held",5);ui_count(6,UI_DETAIL,n,3);ui_pad(9,UI_DETAIL,"Peak",6);ui_count(15,UI_DETAIL,button_peak,5);
 }else if(button_page==1){for(i=0;i<4;++i)ui_value(i,names[(button_pick+i)&7u],button_presses[(button_pick+i)&7u],i==0);ui_status("Press counts");}
 else if(button_page==2){ui_field(0,"Button",names[button_pick],1);ui_value(1,button_units?"Hold ms":"Hold fr",button_units?((uint32_t)button_longest[button_pick]*16742UL)/1000UL:button_longest[button_pick],0);
  ui_value(2,"Taps",button_short[button_pick],0);
  ui_value(3,"Gaps",button_gaps[button_pick],0);
  strcpy(str,"Taps up to ");end=ui_decimal(str+11,button_threshold);*end++=' ';*end++='f';*end++='r';*end=0;ui_status(str);
 }else {
 static const char *const corners[]={"NE","NW","SE","SW"};
 ui_scene(4,0);
 for(i=0;i<4;++i){
  ui_cell((i&1u)?2:8,(i&2u)?13:7,(held&15u)==diagonal_bits[i]?UI_ACTIVE:UI_PASS);
  ui_text(11,7+2*i,corners[i]);
  corner_value=button_diagonal_view?(button_diagonal_view==2?((uint32_t)button_diagonal_peak[i]*16742UL)/1000UL:button_diagonal_peak[i]):button_diagonal[i];
  if(corner_value>99999UL)ui_pad(14,7+2*i,"99K+",5);else ui_count(14,7+2*i,corner_value,5);
 }
 ui_cell(0,UI_DETAIL,0);ui_pad(1,UI_DETAIL,"Opposites",11);ui_count(12,UI_DETAIL,button_opposites,8);ui_status(button_diagonal_view==0?"Entry counts":button_diagonal_view==1?"Longest fr":"Longest ms");}

}
static const bb_keep_t keeps[]={KEEP(button_pick),KEEP(button_threshold),{0,0}};
void buttons_run(void) BANKED {
 uint8_t key,previous=0,pressed,tap,solo=0,use,used=0,i,n,preset;uint16_t chord=0;uint16_t old,now,delta;
 preset=ui_presets("Button presets",presets,notes,initialized);if(preset==255)return;bb_ask=1;bb_keep=keeps;
 if(!initialized){clear_counts();initialized=1;}memset(button_held,0,sizeof(button_held));if(preset){button_pick=4;button_page=preset==4?3:(preset==2 || preset==3)?2:0;button_threshold=1;button_units=(preset==3);}
 screen();show(0);old=bb_frame();
 for(;;){vsync();now=bb_frame();delta=now-old;old=now;use=joypad();key=bb_raw;pressed=key&~previous;n=0;
  for(i=0;i<8;++i){uint8_t mask=1u<<i;
   if(key&mask){++n;if(!(previous&mask)){++button_presses[i];if(button_released[i]<=button_threshold)++button_gaps[i];button_held[i]=0;}
    button_held[i]=button_held[i]>65535u-delta?65535u:button_held[i]+delta;if(button_held[i]>button_longest[i])button_longest[i]=button_held[i];
   }else {if(previous&mask){if(button_held[i]<=button_threshold)++button_short[i];button_held[i]=0;button_released[i]=0;}
    button_released[i]=button_released[i]>65535u-delta?65535u:button_released[i]+delta;}
  }
  for(i=0;i<4;++i){if((key&15u)==diagonal_bits[i]){if((previous&15u)!=diagonal_bits[i])++button_diagonal[i];button_diagonal_hold[i]=button_diagonal_hold[i]>65535u-delta?65535u:button_diagonal_hold[i]+delta;if(button_diagonal_hold[i]>button_diagonal_peak[i])button_diagonal_peak[i]=button_diagonal_hold[i];}else button_diagonal_hold[i]=0;}
  if((((key&3u)==3u) || ((key&12u)==12u)) && !(((previous&3u)==3u) || ((previous&12u)==12u)))++button_opposites;
  if(n>button_peak)button_peak=n;
  /* A, Select and Start act when released, and only when nothing else was
     held, so testing combinations or the return chord changes no settings. A
     stuck button is shown and counted, but it doesn't hold these back. */
  if(use&~used)solo=(used || (use&(uint8_t)(use-1u)))?0:use;
  tap=(!use && (used&solo))?solo:0;if(!use)solo=0;used=use;
  if(tap&J_SELECT){button_page=(button_page+1u)&3u;screen();}
  if(button_page==1 || button_page==2){if(pressed&J_LEFT)button_pick=(button_pick+7u)&7u;if(pressed&J_RIGHT)button_pick=(button_pick+1u)&7u;}
  if(button_page==2){if((pressed&J_UP)&&button_threshold<8)++button_threshold;if((pressed&J_DOWN)&&button_threshold>1)--button_threshold;
   if(tap&J_A)button_units^=1;
  }
  if(button_page && (tap&J_START)){if(ui_confirm("Clear counts?","","",HARMLESS))clear_counts();dialog_closed();screen();key=bb_raw;used=0;now=old=bb_frame();}
  if(button_page==3 && (tap&J_A))button_diagonal_view=(button_diagonal_view+1u)%3u;
  chord=(key&0xf0u)==0xf0u?chord+delta:0;
  if(chord>=60u || bb_code){if(bb_exit())return;dialog_closed();screen();key=bb_raw;used=0;chord=0;now=old=bb_frame();}
  if(key!=previous || pressed || (button_page>=2 && !(now&15u)))show(key);
  else if((now&15u)==8u && button_page!=3)hint(now);
  previous=key;
 }
}
