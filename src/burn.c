#pragma bank 7
#include "bb.h"
#include "tones.h"
#include "sram.h"
extern const uint16_t burn_expected[8];
#ifdef BB_MBC3
extern uint8_t rtc_valid;
#endif
uint32_t burn_seconds,burn_cycles,burn_errors;
uint16_t burn_first_expected,burn_first_read,burn_first_offset;
/* burn_ram_status: 0 not chosen, 1 reading, 2 checked, 3 failed. */
uint8_t burn_first_kind,burn_first_bank,burn_running,burn_bank,burn_ram_status;
static uint16_t expected[8],crc,offset;
static uint8_t duration=1,load=1,fast,onfail,output,motor,ram_check;
static uint8_t seen,titled,timed_out,tapped;
static const char *const presets[]={"","Quick check","Long soak","Output load","SRAM watch"};
static const char *const notes[]={"Keep settings","1 min / medium","30 min / high load",
#ifdef BB_MBC3
 "Audio + RTC"
#elif defined(BB_RUMBLE)
 "Audio + rumble"
#else
 "Audio pulses"
#endif
,"Read only SRAM"};
uint16_t burn_reference(uint8_t bank) BANKED {return burn_expected[bank];}
static const uint8_t minutes[]={1,5,10,30,60,0};
static void fail(uint8_t kind,uint8_t b,uint16_t a,uint16_t want,uint16_t got){if(!burn_errors){burn_first_kind=kind;burn_first_bank=b;burn_first_offset=a;burn_first_expected=want;burn_first_read=got;}++burn_errors;}
static void outputs_off(void){burn_audio(255);
#ifdef BB_RUMBLE
 bb_rumble_stop();
#endif
 bb_cpu(0);}
static void settings(uint8_t page,uint8_t row){ui_page("Burn in",page?"2/2":"1/2",0x70u|page);if(!page){if(minutes[duration])ui_value(0,"Minutes",minutes[duration],row==0);else ui_field(0,"Minutes","Loop",row==0);ui_field(1,"Load",load==0?"Light":load==1?"Medium":"High",row==1);ui_field(2,"CPU",fast?"Double":"Normal",row==2);ui_field(3,"On fail",onfail?"Continue":"Stop",row==3);}else{ui_field(0,"Audio",output==0?"Off":output==1?"Pulse":output==2?"Wave":"Noise",row==0);
#ifdef BB_MBC3
ui_field(1,"RTC",motor?"Watch":"Skip",row==1);
#elif defined(BB_RUMBLE)
ui_value(1,"Motor fr",motor,row==1);
#else
ui_field(1,"Rumble","None",row==1);
#endif
ui_field(2,"SRAM",ram_check?"Verify":"Skip",row==2);ui_field(3,"Work RAM","256 B",0);}ui_line(UI_DETAIL,"");ui_status("Ready");}
/* Minutes and seconds for the first hour, then hours and minutes, then whole
   hours from 100, which keeps the text within its five columns. */
static const char *elapsed(char *s,uint32_t seconds){char *end;uint16_t low;
 if(seconds<3600UL){end=ui_decimal(s,seconds/60UL);*end++=':';low=seconds%60UL;}
 else{end=ui_decimal(s,seconds/3600UL);*end++='h';if(seconds>=360000UL){*end=0;return s;}low=seconds/60UL%60UL;}
 *end++='0'+low/10u;*end++='0'+low%10u;*end=0;return s;}
/* One turn of a run takes several frames, so each part of it looks for a tap. */
static void look(void){tapped|=joypad();}
static void status_body(uint8_t page){if(!page){uint8_t i;char s[12];
 ui_hardware(2,(uint8_t)burn_seconds&3u);
 ui_text(10,6,"Run");ui_pad(14,6,elapsed(s,burn_seconds),5);ui_text(10,8,"Cycles");look();ui_count(10,10,burn_cycles,9);look();ui_text(10,12,"Errors");ui_count(17,12,burn_errors,2);look();
 for(i=0;i<8;++i)ui_cell(10+i,14,burn_first_kind==1 && burn_first_bank==i?UI_FAIL:burn_bank==i?UI_PASS:UI_EMPTY);
}else{vsync();if(burn_first_kind==4){ui_value(0,"RTC reg",burn_first_offset,0);ui_value(1,"Maximum",burn_first_expected,0);ui_value(2,"Read",burn_first_read,0);ui_value(3,"Errors",burn_errors,0);}
 else if(!burn_first_kind){ui_field(0,"Result",burn_cycles?"No error":"Partial",0);ui_value(1,"Cycles",burn_cycles,0);ui_value(2,"Seconds",burn_seconds,0);ui_field(3,"Work RAM","Pass",0);}
 else {if(burn_first_kind==2)ui_field(0,"Area","Work RAM",0);else ui_value(0,"Bank",burn_first_bank,0);
 if(burn_first_kind==1)ui_field(1,"Scope","16K bank",0);else ui_value(1,"Offset",burn_first_offset,0);
 ui_value(2,"Expected",burn_first_expected,0);ui_value(3,"Read",burn_first_read,0);}}ui_line(UI_DETAIL,burn_ram_status==3?"SRAM fail":burn_ram_status==2?"SRAM checked":burn_ram_status==1?"SRAM verify":"SRAM skipped");ui_status(burn_running?"Running":timed_out?"Finished":"Stopped");if(!burn_running)ui_corner(bb_version);}
static void status(uint8_t page){titled=burn_first_kind;ui_screen(page?(burn_first_kind==1?"ROM failure":burn_first_kind==2?"Work RAM fail":burn_first_kind==3?"SRAM failure":burn_first_kind==4?"RTC failure":"No failure"):(burn_running?"Burn run":timed_out?"Burn done":"Burn stop"),page?"2/2":"1/2");status_body(page);}
static const bb_keep_t keeps[]={KEEP(duration),KEEP(load),KEEP(fast),KEEP(onfail),KEEP(output),KEEP(motor),KEEP(ram_check),{0,0}};
void burn_run(void) BANKED {uint8_t row=0,page=0,key,old=0,n,finished=0,i,pattern=0,ram_active=0,draw_wait=0;uint16_t last=0,delta,chunk,a,now;uint32_t phase=0;
#ifdef BB_MBC3
 uint8_t rtc_wait=0;
#endif
 bb_keep=keeps;
 {uint8_t preset=ui_presets("Burn in presets",presets,notes,seen);if(preset==255)return;seen=1;
 if(preset){duration=0;load=1;fast=onfail=output=motor=ram_check=0;
 if(preset==2){duration=3;load=2;fast=(_cpu==CGB_TYPE);}if(preset==3){duration=1;load=2;output=1;motor=1;page=1;}if(preset==4){duration=2;ram_check=1;}}}
 burn_running=0;settings(page,row);
 for(;;){vsync();key=joypad()|tapped;tapped=0;n=key&~old;old=key;
 if(burn_running){now=bb_frame();delta=now-last;last=now;phase+=(uint32_t)delta*70224UL;while(phase>=4194304UL){phase-=4194304UL;++burn_seconds;}
  chunk=load==0?32:load==1?128:256;do{crc=bb_rom_crc(burn_bank,offset,32,crc);offset+=32;chunk-=32;look();}while(chunk);
  if(offset==16384){if(crc!=expected[burn_bank])fail(1,burn_bank,0,expected[burn_bank],crc);crc=0xffff;offset=0;if(++burn_bank==8){burn_bank=0;++burn_cycles;}}
  for(a=0;a<256;++a)bb_shared[a]=(uint8_t)a^pattern;
  look();
  for(a=0;a<256;++a){uint8_t got=*(volatile uint8_t *)&bb_shared[a];if(got!=((uint8_t)a^pattern))fail(2,0,a,(uint8_t)a^pattern,got);}++pattern;look();
  if(ram_active && sram_step()){ram_active=0;burn_ram_status=ram_errors?3:2;if(ram_errors)fail(3,ram_first_bank,ram_first_address,ram_want,ram_got);}
  look();
  /* A record that was read once and no longer loads is a failed read of the
     record itself, which the pattern check never covers. */
  if(ram_check && !ram_active && !offset && !burn_bank){ram_active=sram_begin(0);if(!ram_active){burn_ram_status=3;fail(3,ram_first_bank,ram_first_address,ram_want,ram_got);}}
#ifdef BB_MBC3
  /* One load cycle spans several frames, so count frames rather than
     waiting for an exact frame number the loop may never observe. */
  rtc_wait+=delta;
  if(motor && rtc_wait>=64u){rtc_wait=0;rtc_read(1);if(ram_active)*(volatile uint8_t *)0x0000=0x0a;if(!rtc_valid)for(i=0;i<3;++i)if(rtc_data[i]>(i<2?59:23)){fail(4,0,8u+i,i<2?59:23,rtc_data[i]);break;}}
#endif
  look();timed_out=minutes[duration] && burn_seconds>=(uint32_t)minutes[duration]*60UL;
  if((n&J_B) || (burn_errors && !onfail) || timed_out){if(burn_errors && !onfail)timed_out=0;burn_running=0;finished=1;if(ram_active)sram_end();outputs_off();status(page);bb_step=0;}
  else if(n&J_SELECT){page^=1;status(page);}
  else if((draw_wait+=delta)>=32u){draw_wait=0;if(page && titled!=burn_first_kind)status(page);else status_body(page);}
  continue;
 }
 if(finished){if(n&J_B)return;if(n&J_SELECT){page^=1;status(page);}if(n&(J_A|J_START)){finished=0;settings(page,row);}continue;}
#ifdef BB_RUMBLE
 n|=ui_repeat(key,page && row==1);
#endif
 if(n&J_B)return;if(n&J_SELECT){page^=1;row=0;}if(n&J_UP)row=(row+(page?2u:3u))%(page?3u:4u);if(n&J_DOWN)row=(row+1u)%(page?3u:4u);
 if(n&(J_LEFT|J_RIGHT)){uint8_t add=(n&J_RIGHT)?1:255;if(!page){if(!row)duration=(duration+((add==1)?1:5))%6;else if(row==1)load=(load+((add==1)?1:2))%3;else if(row==2 && _cpu==CGB_TYPE)fast^=1;else if(row==3)onfail^=1;}else {if(!row)output=(output+add)&3;else if(row==1){
#ifdef BB_MBC3
motor^=1;
#elif defined(BB_RUMBLE)
if(add==1 && motor<6)++motor;if(add!=1 && motor)--motor;
#endif
}else if(row==2)ram_check^=1;}}
 if((n&(J_A|J_START)) && ram_check){
  /* A run that can't check the save must not end as if it had. */
  ram_active=sram_begin(0);if(!ram_active){settings(page,row);ui_line(UI_DETAIL,"Write SRAM first");ui_status("Not started");continue;}
 }
 if(n&(J_A|J_START)){timed_out=0;for(i=0;i<8;++i)expected[i]=burn_expected[i];burn_seconds=burn_cycles=burn_errors=phase=0;burn_first_kind=burn_first_bank=burn_first_expected=burn_first_read=burn_first_offset=0;burn_bank=0;offset=0;crc=0xffff;last=bb_frame();burn_running=1;if(output)burn_audio(output==1?0:output==2?2:3);
#ifdef BB_RUMBLE
 if(motor)bb_rumble_start(motor);
#endif
 bb_cpu(fast);burn_ram_status=ram_active=ram_check;page=0;status(page);}else if(n)settings(page,row);
 }
}
