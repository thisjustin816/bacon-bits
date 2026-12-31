#pragma bank 5
#include "bb.h"
/* What the cartridge shows a game, found by reading alone. The only writes
   below $C000 are to $0000-$5FFF: the save memory gate and the bank registers.
   Save memory is on only between gate_on() and gate_off(), and no byte of it is shown or kept. */
#define SAVE_SIZE 0x2000u
#define CHUNK 128u
/* Bytes between two looks at the pad. */
#define SPAN 1024u
#ifdef BB_MBC3
#define PAST_END 128u
#define ASKS "For MBC3 32K clock"
#elif defined(BB_SRAM128)
#define PAST_END 512u
#define ASKS "For MBC5 128K RAM"
#else
#define PAST_END 512u
#define ASKS "For MBC5 64K motor"
#endif
#define BLANK 0u
#define UNSTEADY 255u
enum {NOT_READ,READING,STOPPED,READ};
struct report {
 uint8_t bytes[CHUNK],varies[BB_RAM_BANKS],letter[BB_RAM_BANKS];
 char size[9];
 uint8_t rom,good,bad,save,clock,old,page;
 uint16_t past,sums[BB_RAM_BANKS];
};
#define r (*(struct report *)bb_shared)
typedef char report_fits[sizeof(struct report)<=sizeof(bb_shared)?1:-1];

static uint8_t varied,fresh;
static void gate_on(uint8_t bank) {*(volatile uint8_t *)0x0000u=0x0a;*(volatile uint8_t *)0x4000u=bank;}
static void gate_off(void) {*(volatile uint8_t *)0x4000u=0;*(volatile uint8_t *)0x0000u=0;}
/* Adds the 256 bytes from the page in DE to two running sums in BC, and sets
   varied when one of them differs from first. */
static uint16_t sum_page(const uint8_t *from,uint16_t sums,uint8_t first) __naked {from;sums;first;__asm
 ldhl sp,#2
 ld l,(hl)
 ld h,#0
1$:
 ld a,(de)
 cp a,l
 jr z,2$
 inc h
 jr nz,2$
 inc h
2$:
 add a,b
 ld b,a
 add a,c
 ld c,a
 inc e
 jr nz,1$
 ld a,h
 or a,a
 jr z,3$
 ld (_varied),a
3$:
 pop hl
 inc sp
 jp (hl)
__endasm;}
static uint8_t stop(void) {
 uint8_t key,n;vsync();key=joypad();n=key&~r.old;r.old=key;return n&J_B;
}
static void cell(uint8_t bank,uint8_t tile) {ui_cell(3u+(bank&3u),(BB_RAM_BANKS>8?8u:10u)+(bank>>2),tile);}
static void letters(void) {
 uint8_t i,k;
 for(i=0;i!=BB_RAM_BANKS;++i){k=r.letter[i];cell(i,r.save!=READ?UI_EMPTY:k==BLANK?'-'-32:k==UNSTEADY?'?'-32:'A'-33+k);}
}
static void past_text(char *s) {
 char *end;
 if(r.past==PAST_END){*s++='R';*s++='e';*s++='p';*s++='e';*s++='a';*s++='t';*s++='s';*s=0;return;}
 *s++='B';*s++='a';*s++='n';*s++='k';*s++=' ';end=ui_decimal(s,r.past);*end=0;
}
static const char *save_text(void) {return r.save==READ?r.size:r.save==STOPPED?"Stopped":r.save==READING?"Reading":"Not read";}
/* On a page already shown, each row changes at the top of a frame, ahead of
   the beam, so no letter shows half changed. */
static void row(void) {if(!fresh)vsync();}
static void show(uint8_t page) {
 char s[20];uint8_t running=r.rom==READING || r.save==READING;
 r.page=page;
 fresh=ui_page(page==2u?"Not readable":"Cart report",page==0?"1/3":page==1?"2/3":"3/3",0xd0u|page);
 if(!page){
  row();
  if(r.rom==STOPPED)ui_field(0,"ROM","Stopped",0);
  else {s[0]='0'+r.good;s[1]='/';s[2]='8';s[3]=0;if(r.rom==READ){s[3]=' ';s[4]='g';s[5]='o';s[6]='o';s[7]='d';s[8]=0;}ui_field(0,"ROM",s,0);}
  if(r.rom==READ)past_text(s);
  row();ui_field(1,"Past ROM",r.rom==READ?s:r.rom==STOPPED?"Stopped":"Reading",0);
  row();ui_field(2,"Save RAM",save_text(),0);
#if defined(BB_MBC3)
  row();ui_field(3,"Clock",r.save!=READ?save_text():r.clock==3?"Running":r.clock==2?"Found":r.clock?"Unknown":"No reply",0);
#elif defined(BB_RUMBLE)
  row();ui_field(3,"Motor","By feel",0);
#endif
  if(r.rom==READ && r.good!=8u){s[0]=0;ui_line(UI_DETAIL,"ROM bank   differs");ui_number(10,UI_DETAIL,r.bad);}
  else ui_line(UI_DETAIL,ASKS);
 }else if(page==1){
  ui_hardware(BB_RAM_BANKS>8?5:BB_RAM_BANKS>4?4:3,0);letters();
  ui_text(10,7,"Size");ui_pad(10,9,save_text(),8);ui_text(10,11,"- Blank");
  ui_line(UI_DETAIL,"Like letters match");
 }else{
  ui_text(2,UI_FIELD,"Flash chip size");ui_text(2,UI_FIELD+2,"Flash cart menu");
  ui_text(2,UI_FIELD+4,"Cart registers");ui_text(2,UI_FIELD+6,"Battery");
  ui_line(UI_DETAIL,ASKS);
 }
 ui_status(running?"Reading":r.save==READ?"Nothing written":r.rom==READ?"A: read save RAM":"Stopped");
}
static void read_rom(void) {
 uint8_t bank,page;uint16_t crc;
 r.rom=READING;r.good=0;r.bad=255;show(0);
 for(bank=0;bank!=8u;++bank){
  crc=0xffffu;
  for(page=0;page!=64u;++page){crc=bb_rom_page(bank,page,crc);if((page&1u) && stop()){r.rom=STOPPED;return;}}
  if(crc==burn_reference(bank)){++r.good;vsync();ui_cell(11,UI_FIELD,'0'-32+r.good);}
  else if(r.bad==255u)r.bad=bank;
 }
 for(r.past=8;r.past!=PAST_END && bb_rom_same(r.past);++r.past)if(!(r.past&15u) && stop()){r.rom=STOPPED;return;}
 r.rom=READ;
}
/* A sum of each bank tells banks apart, and a second pass tells a bank that
   does not read the same twice. */
static uint8_t sum_banks(uint8_t again) {
 uint8_t bank,first=0;uint16_t offset,sums;
 for(bank=0;bank!=BB_RAM_BANKS;++bank){
  cell(bank,UI_ACTIVE);sums=0;varied=0;
  for(offset=0;offset!=SAVE_SIZE;offset+=256u){
   gate_on(bank);
   if(!offset)first=*(const uint8_t *)0xa000u;
   sums=sum_page((const uint8_t *)(0xa000u+offset),sums,first);
   gate_off();
   if((offset&(SPAN-1u))==SPAN-256u && stop())return 0;
  }
  if(varied)varied=1;
  if(!again){r.sums[bank]=sums;r.varies[bank]=varied;r.letter[bank]=BLANK;}
  else if(r.sums[bank]!=sums || r.varies[bank]!=varied)r.letter[bank]=UNSTEADY;
  cell(bank,again?UI_PASS:UI_EMPTY);
 }
 return 1;
}
/* 0 different, 1 the same, 2 stopped. */
static uint8_t compare(uint8_t a,uint8_t b) {
 uint8_t i;uint16_t offset;const uint8_t *from=(const uint8_t *)0xa000u;
 for(offset=0;offset!=SAVE_SIZE;offset+=CHUNK){
  gate_on(a);for(i=0;i!=CHUNK;++i)r.bytes[i]=from[i];gate_off();
  gate_on(b);for(i=0;i!=CHUNK && from[i]==r.bytes[i];++i);gate_off();
  if(i!=CHUNK)return 0;
  if((offset&(SPAN-1u))==SPAN-CHUNK && stop())return 2;
  from+=CHUNK;
 }
 return 1;
}
/* Banks with the same letter hold the same bytes. */
static uint8_t name_banks(void) {
 uint8_t bank,other,next=1,answer;
 for(bank=0;bank!=BB_RAM_BANKS;++bank){
  if(r.letter[bank]==UNSTEADY || !r.varies[bank])continue;
  for(other=0;other!=bank;++other){
   if(!r.varies[other] || r.letter[other]==UNSTEADY || r.sums[other]!=r.sums[bank])continue;
   answer=compare(other,bank);if(answer==2u)return 0;
   if(answer){r.letter[bank]=r.letter[other];break;}
  }
  if(r.letter[bank]==BLANK)r.letter[bank]=next++;
 }
 return next;
}
/* Judge each bank bit on its own. A bit repeats when every pair of banks it
   separates matches, and picks other memory when a pair differs and the upper
   bank holds something. Blank banks alone settle nothing: memory that is empty
   reads the same as memory that is not there. */
static void judge_size(uint8_t next) {
 uint8_t bit,bank,x,y,differs,holds,same,separate=0,repeats=0,unknown=0;uint16_t kib;char *end=r.size;const char *t=0;
 for(bank=0;bank!=BB_RAM_BANKS;++bank)if(r.letter[bank]==UNSTEADY)t="Unsteady";
 if(!t && next==1u)t="Unknown";
 if(t){while(*t)*end++=*t++;*end=0;return;}
 for(bit=1;bit!=BB_RAM_BANKS;bit<<=1){
  differs=holds=same=0;
  for(bank=0;bank!=BB_RAM_BANKS;++bank){
   if(bank&bit)continue;
   x=r.letter[bank];y=r.letter[bank|bit];
   if(x!=y){differs=1;if(y)holds=1;}else if(x)same=1;
  }
  if(holds)++separate;else if(same && !differs)++repeats;else ++unknown;
 }
 if(unknown && repeats){*end++='M';*end++='a';*end++='x';*end++=' ';separate+=unknown;}
 kib=unknown && !repeats?(uint16_t)(next-1u)*8u:8u<<separate;
 end=ui_decimal(end,kib);
 if(unknown && repeats){*end++='K';}
 else {*end++=' ';*end++='K';*end++='B';if(unknown)*end++='+';}
 *end=0;
}
static void read_save(void) {
 uint8_t next,k;
#ifdef BB_MBC3
 uint8_t first[5],i;uint16_t since;
#endif
 r.save=READING;show(1);
#ifdef BB_MBC3
 r.clock=rtc_probe();since=bb_frame();for(i=0;i!=5u;++i)first[i]=rtc_data[i];
#endif
 r.save=STOPPED;
 if(!sum_banks(0) || !sum_banks(1))return;
 next=name_banks();for(k=0;k!=CHUNK;++k)r.bytes[k]=0;
 if(!next)return;
 judge_size(next);
#ifdef BB_MBC3
 while((uint16_t)(bb_frame()-since)<130u)if(stop())return;
 if(r.clock==2u && rtc_probe()==2u)for(i=0;i!=5u;++i)if(rtc_data[i]!=first[i])r.clock=3;
#endif
 r.save=READ;
}
void report_run(void) BANKED {
 uint8_t n;
 r.save=NOT_READ;r.old=joypad();read_rom();show(0);
 for(;;){
  /* The press that stopped a read must not also leave the report. */
  ui_release();
  while(!(n=joypad()&(J_A|J_B|J_SELECT)))vsync();
  if(n&J_B)return;
  if(n&J_SELECT)show(r.page==2u?0:r.page+1u);
  else {
   r.old=n;
   if(r.rom!=READ)read_rom();
   else if(ui_confirm("Read save RAM?","Nothing is written"))read_save();
   show(0);
  }
 }
}
