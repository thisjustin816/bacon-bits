#pragma bank 3
#include "bb.h"
/* Reads every ROM bank past the program's eight. Each holds its own number
   at the start, the middle and the end of the bank, and noise with a checksum
   between them, so a bank that shows up in the wrong place names itself. It
   writes only the ROM bank registers. */
#define FIRST 8u
#define KEYS_EVERY 4u
#define REPEATS 16u
#if BB_ROM_BANKS==512
#define LINES 9u
#define SPACE "8 MiB, 512 banks"
#elif BB_ROM_BANKS==128
#define LINES 7u
#define SPACE "2 MiB, 128 banks"
#else
#error "Big ROM is written for 128 or 512 banks"
#endif
enum {NOT_RUN,READING,STOPPED,PASS,FAIL};
enum {NO_TAG,WRONG_BANK,BAD_DATA};
static const uint16_t edges[]={0,0x2000u,0x3ff8u};
static uint8_t whole,state,jumps,jumps_good,old,fault,line,page;
static uint16_t reached,good,first,shown;

static uint8_t stop(void) {uint8_t key,n;vsync();key=joypad();n=key&~old;old=key;return n&J_B;}
/* Keeps the first wrong bank: what it showed, and the one address line that
   explains it, if one does. */
static void wrong(uint16_t bank,uint16_t tag) {
 uint16_t bits;uint8_t i;
 if(first!=BB_ROM_BANKS)return;
 first=bank;line=0;
 if(tag==BB_ROM_BANKS){
  /* The program's banks carry no number, so ask whether this is one of them. */
  if(!bb_rom_same(bank,(uint8_t)bank&7u)){fault=NO_TAG;return;}
  tag=bank&7u;
 }
 shown=tag;bits=tag^bank;fault=bits?WRONG_BANK:BAD_DATA;
 if(bits && !(bits&(bits-1u)))for(i=0;i!=LINES;++i)if(bits&(1u<<i))line=14u+i;
}
static uint8_t tagged(uint16_t bank) {
 uint8_t i;uint16_t tag;
 for(i=0;i!=3u;++i){tag=bb_large_tag(bank,edges[i]);if(tag!=bank){wrong(bank,tag);return 0;}}
 return 1;
}
static char *ratio(char *s,uint16_t a,uint16_t b) {s=ui_decimal(s,a);*s++='/';s=ui_decimal(s,b);*s=0;return s;}
static void counts(void) {
 char s[12];
 ratio(s,good,BB_ROM_BANKS-FIRST);vsync();ui_field(1,"Banks",state==NOT_RUN?"-":s,0);
 ratio(s,jumps_good,LINES*2u);vsync();ui_field(2,"Jumps",state==NOT_RUN?"-":s,0);
}
static void show(void) {
 char s[9],*end;
 ui_page("Big ROM",page?"2/2":"1/2",0xe0u|page);
 if(page && state>=STOPPED)ui_version(UI_DETAIL);
 if(!page){
  vsync();ui_field(0,"Check",whole?"All data":"Numbers",state!=READING);
  counts();
  vsync();ui_field(3,"Result",state==PASS?"Pass":state==FAIL?"Fail":state==STOPPED?"Stopped":state==READING?"Reading":"Not run",0);
  ui_line(UI_DETAIL,SPACE);
  ui_corner(state>=STOPPED?bb_version:"");ui_status(state==READING?"B: stop":"A: read");
  return;
 }
 if(first==BB_ROM_BANKS){
  vsync();ui_field(0,"Bank","-",0);vsync();ui_field(1,"Shows","-",0);vsync();ui_field(2,"Line","-",0);
  ui_status(state==PASS?"None wrong":"None found yet");return;
 }
 vsync();ui_value(0,"Bank",first,0);
 if(fault==WRONG_BANK){s[0]='B';s[1]='a';s[2]='n';s[3]='k';s[4]=' ';end=ui_decimal(s+5,shown);*end=0;}
 vsync();ui_field(1,"Shows",fault==WRONG_BANK?s:fault==BAD_DATA?"Bad data":"No tag",0);
 if(line){s[0]='A';end=ui_decimal(s+1,line);*end=0;}
 vsync();ui_field(2,"Line",line?s:"-",0);
 ui_status("First wrong bank");
}
static uint8_t in_order(void) {
 uint8_t i,part;uint16_t crc;
 for(reached=FIRST;reached!=BB_ROM_BANKS;++reached){
  i=tagged(reached);
  if(whole){
   crc=0xffffu;
   for(part=0;part!=64u;++part){crc=bb_large_page(reached,part,crc);if((part&3u)==3u && stop())return 0;}
   if(i && crc){i=0;wrong(reached,reached);}
  }else if(!(reached&(KEYS_EVERY-1u)) && stop())return 0;
  if(i)++good;
  if(whole || !(reached&15u))counts();
 }
 return 1;
}
/* Swings one bank line at a time, from the lowest and from the highest bank
   that can, with nothing between the two reads. */
static uint8_t swing(uint16_t a,uint16_t b) {
 uint8_t i,ok=1;uint16_t x,y;
 for(i=0;i!=REPEATS;++i){
  x=bb_large_tag(a,0);y=bb_large_tag(b,0x3ff8u);
  if(x!=a){wrong(a,x);ok=0;}
  if(y!=b){wrong(b,y);ok=0;}
 }
 return ok;
}
static uint8_t far_jumps(void) {
 uint8_t i;uint16_t bit=1,low;
 for(i=0;i!=LINES;++i,bit<<=1){
  low=bit==FIRST?16u:FIRST;
  jumps_good+=swing(low,low^bit);jumps_good+=swing(BB_ROM_BANKS-1u,(BB_ROM_BANKS-1u)^bit);
  if(stop())return 0;
 }
 return 1;
}
static void read_all(void) {
 page=0;good=0;jumps_good=0;first=BB_ROM_BANKS;state=READING;show();
 state=!in_order() || !far_jumps()?STOPPED:first==BB_ROM_BANKS?PASS:FAIL;bb_step=0;
}
static const bb_keep_t keeps[]={KEEP(whole),KEEP(state),KEEP(first),{0,0}};
void large_run(void) BANKED {
 uint8_t n;
 bb_keep=keeps;page=0;old=joypad();if(state==NOT_RUN)first=BB_ROM_BANKS;show();
 for(;;){
  /* The press that stopped a read must not also leave. */
  ui_release();
  while(!(n=joypad()&(J_A|J_B|J_SELECT|J_START|J_LEFT|J_RIGHT)))vsync();
  if(n&J_B)return;
  if(n&J_SELECT)page^=1u;
  else if(n&(J_A|J_START)){old=n;read_all();}
  else if(!page){whole^=1u;state=NOT_RUN;first=BB_ROM_BANKS;}
  show();
 }
}
