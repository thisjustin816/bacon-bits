#pragma bank 5
#include "bb.h"
#include <string.h>
#define R ((volatile uint8_t *)0xc000u)
/* B changes the mode here, so the page says what does leave. */
#define LEAVE "Hold A+B+Sel+Start"
static uint8_t rumble_leave,rumble_ready,rumble_last_page=255;
static uint8_t trace[768];
static const uint8_t visible_offsets[]={0,1,2,3,4,5,17,24,25,26,28,30,31,32};
static uint8_t previous_view[14];
static const char *const modes[]={"Pattern","On sweep","Off sweep","Preset"};
#include <rumble_presets.h>
/* First tile of each row of the trace, for its two sets. The second set fits
   between Rumble's art, the menu's focus tiles and the end of the tiles. */
static const uint8_t trace_tiles[2][3]={{160,176,192},{140,208,240}};
static void waveform(void) {
 static uint8_t set;
 uint8_t x,y,i,high,last=0;uint16_t at;
 memset(trace,0,sizeof(trace));
 for(x=0;x<128;++x){high=(R[3]==1)?(x<(uint16_t)R[5]*4u):(R[3]==2)?(x>=R[5]*4u):((R[0]>>(x>>4))&1u);
  y=high?4:16;at=((uint16_t)(y>>3)*16u+(x>>3))*16u+(y&7u)*2u;trace[at+1]|=0x80u>>(x&7u);
  if(x && high!=last)for(i=4;i<=16;++i){at=((uint16_t)(i>>3)*16u+(x>>3))*16u+(i&7u)*2u;trace[at+1]|=0x80u>>(x&7u);}last=high;
  /* In the pattern editor, underline the bit Left/Right selects. */
  if(R[3]==0 && (x>>4)==R[1] && (x&15u)>=2u && (x&15u)<14u)for(i=20;i<22;++i){at=((uint16_t)(i>>3)*16u+(x>>3))*16u+(i&7u)*2u;trace[at+1]|=0x80u>>(x&7u);}
 }
 /* Writing 48 tiles takes frames, so the new trace goes into the set that is
    off screen, and one VBlank points the map at it. */
 set^=1u;
 for(y=0;y!=3u;++y)set_bkg_data(trace_tiles[set][y],16,trace+y*256u);
 for(i=0;i!=48u;++i)trace[i]=trace_tiles[set][i>>4]+(i&15u);
 vsync();set_bkg_tiles(2,11,16,3,trace);
}
void rumble_ui_reset(void) BANKED {rumble_leave=0;rumble_ready=0;rumble_last_page=255;}
void rumble_view(void) BANKED {
 uint8_t detail=!!(R[7]&4u),width,i,changed=0,fresh,trace_changed,turned;char s[12],total[12],*end;uint32_t nominal_ms;
 fresh=!rumble_ready || detail!=rumble_last_page;
 for(i=0;i<14;++i)if(previous_view[i]!=R[visible_offsets[i]])changed=1;
 if(!fresh && !changed)return;
 trace_changed=fresh || previous_view[0]!=R[0] || previous_view[1]!=R[1] || previous_view[3]!=R[3] || previous_view[5]!=R[5];
 turned=previous_view[6]!=R[17];
 for(i=0;i<14;++i)previous_view[i]=R[visible_offsets[i]];
 if(fresh){ui_screen("Rumble",detail?"2/2":"1/2");rumble_ready=1;rumble_last_page=detail;}
 if(detail){
  ui_value(0,R[24]?"Bit ms":"Bit fr",R[24]?R[2]:R[25],0);ui_field(1,"Prespin",R[4]?"On":"Off",0);
  if(R[26])ui_value(2,"Run bits",R[26],0);else ui_field(2,"Run bits","Hold",0);
  ui_value(3,"Gap bits",R[28],0);ui_line(UI_DETAIL,LEAVE);
 }else{
  if(R[3]==1 || R[3]==2){end=ui_decimal(s,R[5]);*end++=' ';*end++='b';*end++='i';*end++='t';if(R[5]!=1)*end++='s';}
  else {end=ui_decimal(s,R[24]?R[2]:R[25]);*end++=' ';*end++=R[24]?'m':'f';*end++=R[24]?'s':'r';}
  *end=0;
  width=(R[3]==1 || R[3]==2)?R[5]:8;
  nominal_ms=R[24]?(uint16_t)width*R[2]:((uint32_t)width*R[25]*16742UL+500u)/1000u;
  end=ui_decimal(total,nominal_ms);*end++=' ';*end++='m';*end++='s';*end=0;
  /* The slow work is done, so the motor, the trace and the readings all change
     in one frame. A change of the motor's pose waits for VBlank by itself. */
  ui_scene(3,R[17]?1:0);
  if(trace_changed)waveform();else if(!turned)vsync();
  ui_pad(9,7,modes[R[3]],10);
  if(R[3]==3){i=strlen(names[R[30]])<11u;ui_pad(8,9,"",i);ui_pad(8+i,9,names[R[30]],11-i);}
  else {ui_pad(8,9,"",2);ui_pad(10,9,s,9);}
  ui_corner(total);
  if(R[3]==1 || R[3]==2){ui_cell(0,UI_DETAIL,0);ui_pad(1,UI_DETAIL,"Felt at",11);if(R[31+(R[3]==2)])ui_count(12,UI_DETAIL,R[31+(R[3]==2)],8);else ui_pad(12,UI_DETAIL,"None",8);}
  else ui_line(UI_DETAIL,rumble_leave?LEAVE:"Hold Sel: timing");
 }
 ui_status(R[17]?"Running":detail?"Timing settings":"Stopped");
 /* The assembly loop reads keys itself, so uncover the screen here. */
 ui_reveal();
}
/* The first page names its other page and the way out in turn. A sweep needs
   the line for its reading. */
void rumble_hint(void) BANKED {
 if(R[3]==1 || R[3]==2 || rumble_last_page)return;
 rumble_leave^=1u;ui_line(UI_DETAIL,rumble_leave?LEAVE:"Hold Sel: timing");
}
