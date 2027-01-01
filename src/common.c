#include "bb.h"
#include "crc_table.h"
#include <version.h>
#include <string.h>
uint8_t bb_fast;
char *ui_decimal(char *out,uint32_t n) {
 static const uint16_t power[]={10000u,1000u,100u,10u};
 char digits[10];uint8_t count=0;
 /* Most readings fit in 16 bits, where subtracting powers of ten avoids
    division, so a live redraw leaves the time to the test. */
 if(n<=65535UL){
  uint16_t low=(uint16_t)n;uint8_t i,digit,shown=0;
  for(i=0;i!=4;++i){
   for(digit=0;low>=power[i];++digit)low-=power[i];
   if(digit || shown){*out++=(char)('0'+digit);shown=1;}
  }
  *out++=(char)('0'+(uint8_t)low);*out=0;return out;
 }
 do {digits[count++]=(char)('0'+n%10UL);n/=10UL;}while(n);
 while(count)*out++=digits[--count];*out=0;return out;
}
uint8_t ui_number(uint8_t x,uint8_t y,uint32_t n) {
 static const uint32_t limit[]={1UL,10UL,100UL,1000UL,10000UL,100000UL,1000000UL,10000000UL,100000000UL,1000000000UL};
 char s[12],*end;uint8_t unit=0,width=19u-x;if(x>=19u)return x;
 while(width<10u && n>=limit[width-(unit!=0)]){
  if(width<3u || unit==3){ui_cell(x,y,'+'-32u);return x+1u;}n/=1000u;++unit;
 }
 end=ui_decimal(s,n);if(unit)*end++=" KMG"[unit];*end=0;ui_text(x,y,s);return x+(uint8_t)(end-s);
}
/* Live readings are rewritten in place and only the cells past the new text
   are blanked. Clearing a field first shows it empty for a frame. */
void ui_pad(uint8_t x,uint8_t y,const char *s,uint8_t width) {
 uint8_t end=x;while(*s && end<x+width)ui_cell(end++,y,(uint8_t)*s++-32u);
 if(end<x+width)fill_bkg_rect(end,y,x+width-end,1,0);
}
void ui_count(uint8_t x,uint8_t y,uint32_t n,uint8_t width) {
 uint8_t end=ui_number(x,y,n);if(end<x+width)fill_bkg_rect(end,y,x+width-end,1,0);
}
void ui_line(uint8_t y,const char *text) {ui_cell(0,y,0);ui_pad(1,y,text,19);}
/* The title and page count sit in the body box's top border, each with a
   blank cell either side so the border never touches a letter. */
void ui_frame(uint8_t bottom,const char *title,const char *page) {
 uint8_t n=strlen(page);
 ui_box(UI_TOP,bottom);ui_cell(1,UI_TOP,0);ui_text(2,UI_TOP,title);ui_cell(2u+strlen(title),UI_TOP,0);
 if(n){ui_cell(17u-n,UI_TOP,0);ui_text(18u-n,UI_TOP,page);ui_cell(18,UI_TOP,0);}
}
void ui_screen(const char *title,const char *page) {ui_init();ui_frame(UI_BOTTOM,title,page);}
/* A settings page redraws only when another screen or page was shown since;
   otherwise its fields are rewritten in place. Returns 1 after a redraw. */
uint8_t ui_page(const char *title,const char *page,uint8_t key) {
 static uint16_t revision;static uint8_t shown=255;
 if(revision==ui_revision && shown==key)return 0;
 ui_screen(title,page);revision=ui_revision;shown=key;return 1;
}
void ui_field(uint8_t row,const char *label,const char *value,uint8_t selected) {
 uint8_t y=UI_FIELD+2u*row;
 ui_cell(1,y,selected?UI_CURSOR:0);ui_pad(2,y,label,9);ui_pad(11,y,value,8);
}
void ui_value(uint8_t row,const char *label,uint32_t value,uint8_t selected) {char s[11];if(value>99999999UL){ui_field(row,label,"99M+",selected);return;}ui_decimal(s,value);ui_field(row,label,s,selected);}
/* Wait while the display is on a row or about to be, so that a word written
   there next never shows half old and half new. */
void ui_beam(uint8_t y) {y=y*8u-20u;while((uint8_t)(LY_REG-y)<28u);}
/* The status sits in the bottom border as the title does in the top one.
   A shorter status puts back the border a longer one covered. */
void ui_status(const char *text) {
 static uint16_t revision;static uint8_t shown;
 uint8_t n=strlen(text);
 if(revision!=ui_revision)shown=0;
 if(n){ui_cell(1,UI_BOTTOM,0);ui_text(2,UI_BOTTOM,text);ui_cell(2u+n,UI_BOTTOM,0);}
 if(shown>n)fill_bkg_rect(n?3u+n:1u,UI_BOTTOM,n?shown-n:shown+2u,1,UI_CHROME+0);
 shown=n;revision=ui_revision;
}
/* A reading for the right end of the bottom border, such as a timer. */
void ui_corner(const char *text) {
 static uint16_t revision;static uint8_t shown;
 uint8_t n=strlen(text);
 if(revision!=ui_revision)shown=0;
 if(shown>n)fill_bkg_rect(17u-shown,UI_BOTTOM,shown-n+(n?0:2u),1,UI_CHROME+0);
 if(n){ui_cell(17u-n,UI_BOTTOM,0);ui_text(18u-n,UI_BOTTOM,text);ui_cell(18,UI_BOTTOM,0);}
 shown=n;revision=ui_revision;
}
const char bb_version[]=BB_VERSION;
void ui_version(uint8_t y) {ui_text(20u-sizeof(bb_version),y,bb_version);}
/* A button bounces as it closes, so one released reading proves nothing: the
   screen after a list would take the still-held button as a new press. One that
   is still down after a second may never come up, so it counts as stuck. */
void ui_release(void) {
 uint8_t quiet=0,waited=0,key;
 while(quiet<3u){vsync();key=joypad();if(!key){++quiet;continue;}quiet=0;if(++waited>=60u){bb_stuck|=key;bb_watch=1;}}
}
/* Left or Right held alone on a number presses again after 24 polls, then every
   6, then at every poll. Call it once a poll; number is 0 on any other row. */
uint8_t ui_repeat(uint8_t key,uint8_t number) {
 static uint8_t held,polls;
 if(!number || key!=held || (key!=J_LEFT && key!=J_RIGHT)){held=key;polls=0;return 0;}
 if(polls<84u){++polls;return polls>=24u && polls%6u==0?key:0;}
 return key;
}
/* Some answers erase a save, so Yes takes one button pressed and let go by
   itself: everything up for six frames, then A or Start alone, then everything
   up for six frames more. The button stays down without a gap for six frames
   where hold names it on the bottom line, and for one where hold is empty. A
   shorter press is ignored. Two buttons down together, or any other button, put
   the cursor back on No. */
#define QUIET 6u
#define STEADY 6u
uint8_t ui_confirm(const char *message,const char *note,const char *more,const char *hold) {
 uint8_t steady=*hold?STEADY:1u,key,n,old=0,yes=0,quiet=0,alone=0,down=0;
 ui_screen("Confirm","");ui_text(2,UI_FIELD,message);ui_text(2,8,note);ui_text(2,10,more);ui_text(1,UI_DETAIL,hold);ui_text(5,12,"No");ui_text(5,14,"Yes");ui_cell(3,12,UI_CURSOR);
 ui_release();bb_step=0;
 for(;;){vsync();key=joypad();n=key&~old;old=key;
  if((n&J_B) || bb_code){yes=0;break;}
  if(!yes && (n&(J_A|J_START)))break;
  if((key&(key-1u)) || (n&(J_LEFT|J_RIGHT|J_SELECT)) || (alone && (key&~alone)))alone=yes=0;
  else if(n&(J_UP|J_DOWN))yes^=1u;
  else if((n&(J_A|J_START)) && !alone && quiet==QUIET){alone=key;down=0;}
  if(alone){
   if(key){if(down<steady)++down;}
   else if(down<steady)down=0;
   if(!key && quiet==QUIET-1u){if(down==steady)break;alone=0;}
  }
  if(key)quiet=0;else if(quiet!=QUIET)++quiet;
  ui_cell(3,12,yes?0:UI_CURSOR);ui_cell(3,14,yes?UI_CURSOR:0);
 }
 ui_release();bb_step=0;return yes;
}
uint16_t bb_rom_crc(uint8_t bank,uint16_t offset,uint16_t count,uint16_t crc) NONBANKED {
 uint8_t saved=CURRENT_BANK,value;uint16_t address;
 if(bank)SWITCH_ROM(bank);
 while(count--){address=bank?0x4000u+offset:offset;
  if(!(bank==0 && (offset==0x14eu || offset==0x14fu)) && !(bank==7 && offset<16u)) {
   value=*(const uint8_t *)address;crc=(crc<<8)^crc_table[(crc>>8)^value];
  }++offset;
 }
 SWITCH_ROM(saved);return crc;
}
/* Extends a CRC in BC over the 256 bytes from the page in DE, at 120 cycles a
   byte against more than 1,000 for bb_rom_crc. Burn In keeps the slower one, whose
   cost sets its load. */
static uint16_t crc_page(const uint8_t *from,uint16_t crc) NONBANKED __naked {from;crc;__asm
1$:
 ld a,(de)
 xor a,b
 ld l,a
 ld h,#0
 add hl,hl
 ld a,l
 add a,#<(_crc_table)
 ld l,a
 ld a,h
 adc a,#>(_crc_table)
 ld h,a
 ld a,(hl+)
 ld h,(hl)
 ld l,a
 ld a,c
 xor a,h
 ld b,a
 ld c,l
 inc e
 jr nz,1$
 ret
__endasm;}
uint16_t bb_rom_page(uint8_t bank,uint8_t page,uint16_t crc) NONBANKED {
 uint8_t saved=CURRENT_BANK;
 /* These two pages hold bytes that the checksums leave out. */
 if((!bank && page==1u) || (bank==7u && !page))return bb_rom_crc(bank,(uint16_t)page<<8,256,crc);
 if(bank)SWITCH_ROM(bank);
 crc=crc_page((const uint8_t *)((uint16_t)(bank?page+0x40u:page)<<8),crc);
 SWITCH_ROM(saved);return crc;
}
/* MBC5 keeps the ninth bank bit in a register of its own; on MBC3 that address
   is the bank register itself. */
static void map_bank(uint16_t bank) NONBANKED {
#ifndef BB_MBC3
 *(volatile uint8_t *)0x3000u=bank>>8;
#endif
 SWITCH_ROM((uint8_t)bank);
}
/* 1 when a bank shows the same sample as own: 32 bytes, 64 apart, over 2 KiB
   of the bank. Only the answer leaves this function, never the bytes. */
uint8_t bb_rom_same(uint16_t bank,uint8_t own) NONBANKED {
 uint8_t saved=CURRENT_BANK,want[32],i,same=1;const uint8_t *from;
 if(own)SWITCH_ROM(own);
 from=(const uint8_t *)(own?0x4800u:0x0800u);for(i=0;i!=32u;++i){want[i]=*from;from+=64;}
 map_bank(bank);
 from=(const uint8_t *)0x4800u;for(i=0;i!=32u;++i){if(*from!=want[i])same=0;from+=64;}
 map_bank(saved);return same;
}
#ifdef BB_LARGE
uint16_t bb_large_page(uint16_t bank,uint8_t page,uint16_t crc) NONBANKED {
 uint8_t saved=CURRENT_BANK;
 map_bank(bank);crc=crc_page((const uint8_t *)((uint16_t)(page+0x40u)<<8),crc);map_bank(saved);return crc;
}
/* The bank number at an offset, or BB_ROM_BANKS when no number is there. It is
   stored with its complement, so open or stuck data lines never pass for one. */
uint16_t bb_large_tag(uint16_t bank,uint16_t offset) NONBANKED {
 uint8_t saved=CURRENT_BANK;uint16_t n,check;
 map_bank(bank);n=*(const uint16_t *)(0x4000u+offset);check=*(const uint16_t *)(0x4002u+offset);map_bank(saved);
 return check==(uint16_t)~n && n<BB_ROM_BANKS?n:BB_ROM_BANKS;
}
#endif
void bb_cpu(uint8_t fast) NONBANKED {
 uint8_t mask;
 if(_cpu!=CGB_TYPE){bb_fast=0;return;}
 bb_fast=KEY1_REG>>7;if(bb_fast==!!fast)return;
 mask=IE_REG;disable_interrupts();IE_REG=0;IF_REG=0;P1_REG=0x30;KEY1_REG|=1;
 __asm .db 0x10,0x00 __endasm;
 bb_fast=KEY1_REG>>7;IE_REG=mask;enable_interrupts();
}

uint8_t ui_presets(const char *title,const char *const *names,const char *const *notes,uint8_t seen) {
 uint8_t i,pick=seen?0:1,key,old=0,n;
 bb_step=0;
 ui_init();ui_frame(UI_BOTTOM,title,"");
 for(i=0;i<5;++i)ui_text(3,UI_FIELD+i*2,i?names[i]:(seen?"Continue":"Manual"));
 ui_cell(1,UI_FIELD+pick*2,UI_CURSOR);ui_text(1,UI_DETAIL,notes[pick]);ui_release();
 for(;;){vsync();key=joypad();n=key&~old;old=key;
  if(n&J_B){pick=255;break;}if(n&(J_A|J_START))break;
  if(n&(J_UP|J_DOWN)){ui_cell(1,UI_FIELD+pick*2,0);pick=(pick+((n&J_UP)?4u:1u))%5u;ui_cell(1,UI_FIELD+pick*2,UI_CURSOR);ui_line(UI_DETAIL,notes[pick]);}
 }ui_release();bb_step=0;return pick;
}

uint16_t bb_frame(void) NONBANKED {uint16_t value;CRITICAL {value=sys_time;}return value;}

/* MBC5 drives the motor from bit 3 of the SRAM bank register. The VBlank
   handler keeps the bank the main loop selected, so SRAM checks can run
   while the motor pulses. It must stay in bank 0: Burn In maps other ROM
   banks while it checksums them. */
uint8_t bb_ram_bank,bb_rumble_bit;
static uint8_t rumble_frames,rumble_phase;
static void rumble_tick(void) NONBANKED {
 if(++rumble_phase>=60u)rumble_phase=0;
 bb_rumble_bit=rumble_phase<rumble_frames?8u:0u;
 *(volatile uint8_t *)0x4000u=bb_ram_bank|bb_rumble_bit;
}
void bb_rumble_start(uint8_t frames) NONBANKED {rumble_frames=frames;rumble_phase=59;CRITICAL{add_VBL(rumble_tick);}}
void bb_rumble_stop(void) NONBANKED {CRITICAL{remove_VBL(rumble_tick);}bb_rumble_bit=0;*(volatile uint8_t *)0x4000u=bb_ram_bank;}

#undef joypad
/* Buttons as read, and those that count as stuck: joypad() leaves them out until
   they come up, so a dead contact neither blocks a screen nor answers it. */
uint8_t bb_raw,bb_stuck;
/* Set while bb_stuck or bb_leaving needs more than the plain reading. */
uint8_t bb_watch;
/* Up, Up, Down, Down, Left, Right, Left, Right leaves any test without A, B,
   Select or Start. Where bb_ask is set the test shows its own dialog, so the code
   only sets bb_code; everywhere else B is pressed until the menu is back. */
uint8_t bb_ask=1,bb_code,bb_leaving,bb_step;
const bb_keep_t *bb_keep;
/* Copies the settings aside, or back. Only the return dialog uses that buffer
   otherwise, and it clears bb_keep first. */
void bb_settings(uint8_t back) NONBANKED {
 const bb_keep_t *k;uint8_t *to=saved_tiles,*at;uint8_t n;
 if(!bb_keep)return;
 for(k=bb_keep;(n=k->size)!=0;++k)for(at=k->at;n;--n,++at,++to)if(back)*at=*to;else *to=*at;
}
static void way_out(uint8_t before) {
 static const uint8_t code[]={J_UP,J_UP,J_DOWN,J_DOWN,J_LEFT,J_RIGHT,J_LEFT,J_RIGHT};
 static uint16_t last;
 uint8_t pad=bb_raw&15u,pressed=bb_raw&~before;uint16_t now;
 if(!pressed)return;
 if(pressed&0xf0u){bb_step=0;return;}
 now=bb_frame();if((uint16_t)(now-last)>120u)bb_step=0;last=now;
 if(pad==code[bb_step]){
  if(!bb_step)bb_settings(0);
  if(++bb_step==sizeof(code)){bb_step=0;if(bb_ask)bb_code=1;else {bb_settings(1);bb_leaving=1;}}
 }
 /* A worn contact can close twice, so the last direction again changes nothing. */
 else if(!bb_step || pad!=code[bb_step-1u]){bb_step=0;if(pad==J_UP){bb_step=1;bb_settings(0);}}
}
void bb_tap(uint8_t pad) NONBANKED {uint8_t before=bb_raw;bb_raw|=pad;way_out(before);}
uint8_t bb_leave(void) NONBANKED {return bb_code || (bb_raw&0xf0u)==0xf0u;}
static uint8_t reading(void) {
 uint8_t raw,before=bb_raw;
 ui_reveal();raw=joypad();
 if(raw!=before){bb_raw=raw;way_out(before);
  /* The settings are back, so the test must not see the last press. */
  if(bb_leaving){bb_watch=1;return 0;}
 }
 return raw;
}
/* The answer while a button counts as stuck or the way out runs. */
static uint8_t masked(void) {
 static uint8_t up,turn;uint8_t raw;
 /* Every B of the way out redraws a screen, which stays covered. */
 if(bb_leaving)return (++turn&4u)?J_B:0;
 bb_watch=bb_stuck;raw=reading();
 if(!(bb_stuck&~raw))up=0;else if(++up==3u){up=0;bb_stuck&=raw;}
 return raw&~bb_stuck;
}
/* Infrared stops reading its port while this runs, so an idle frame costs one
   test here and one in reading(). */
uint8_t bb_joypad(void) NONBANKED {return bb_watch?masked():reading();}
