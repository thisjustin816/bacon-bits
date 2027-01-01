#include "bb.h"
#include "art.h"
#include "logo.h"
#include <version.h>
#include <string.h>

uint8_t selected_test,bb_keys,bb_raw_rumble;
uint16_t ui_revision;
uint8_t bb_tiles_dirty=UI_TILES_ALL,bb_cover_dirty=1,bb_header_dirty;
static uint8_t covered;
/* A blank window over rows 3-17 hides a screen while it is rebuilt, so a
   change shows the old screen, then the finished new one. */
void ui_cover(void) NONBANKED {
 if(bb_cover_dirty){LCDC_REG|=0x40u;fill_win_rect(0,0,20,15,0);if(_cpu==CGB_TYPE){VBK_REG=1;fill_win_rect(0,0,20,15,0);VBK_REG=0;}bb_cover_dirty=0;}
 LCDC_REG|=0x40u;WX_REG=7;WY_REG=24;
 /* Inside VBlank the change already lands on a frame boundary. */
 if(LY_REG<144u)vsync();
 SHOW_WIN;covered=1;
}
void ui_reveal(void) NONBANKED {if(covered){if(LY_REG<144u)vsync();HIDE_WIN;covered=0;}}
uint8_t saved_tiles[360];
static uint8_t saved_attrs[360];
static palette_color_t saved_palette[4];
static const palette_color_t breakfast[16] = {
 RGB(31,30,27),RGB(31,24,6),RGB(23,9,7),RGB(8,5,4),
 RGB(19,26,30),RGB(31,30,27),RGB(23,9,7),RGB(8,5,4),
 RGB(31,30,27),RGB(28,27,23),RGB(23,9,7),RGB(8,5,4),
 RGB(31,24,6),RGB(31,30,27),RGB(23,9,7),RGB(8,5,4)
};
#define BRAND_NAME "Bacon Bit Bench"
/* The tests in menu order, which tools/cards.py repeats for the art. The fourth
   card is the one test only that release has; the 128 KiB release has neither a
   clock nor a motor. An MBC3 cartridge has no light to drive. A large release
   adds one card at the end. */
enum {T_PLATFORM,T_REPORT,T_LINK,T_OWN,T_AUDIO,T_BUTTONS,T_DISPLAY,T_SRAM,T_BURN,T_LED,T_IR,T_FLICKER,T_PRINTER,T_SLOWDOWN,T_LARGE};
typedef struct {const char *label;uint8_t test;} card_t;
static const card_t cards[]={{"Platform",T_PLATFORM},{"Report",T_REPORT},{"Link",T_LINK},
#if defined(BB_MBC3)
{"Clock",T_OWN},
#elif defined(BB_RUMBLE)
{"Rumble",T_OWN},
#endif
{"Audio",T_AUDIO},{"Buttons",T_BUTTONS},{"Display",T_DISPLAY},{"SRAM",T_SRAM},{"Burn in",T_BURN},
#ifndef BB_MBC3
{"Cart LED",T_LED},
#endif
{"Infrared",T_IR},{"Flicker",T_FLICKER},{"Printer",T_PRINTER},{"Slowdown",T_SLOWDOWN},
#ifdef BB_LARGE
{"Big ROM",T_LARGE},
#endif
};
#define CARDS ((uint8_t)(sizeof(cards)/sizeof(cards[0])))
/* Menu-only slots hold half-cell shifts for odd-length labels, n+1
   for a label of n letters; tools/check_build.py checks that every page fits.
   The period and the plus sign stay out of them, because the version uses them. ui_init reloads the
   complete font before entering any test or dialog. */
static const uint8_t label_slots[]={1,2,3,4,5,6,7,8,9,10,12,13,15,26,27,28,29,30,31,32,59,60,91,93};
void ui_cell(uint8_t x,uint8_t y,uint8_t tile) {set_bkg_tile_xy(x,y,tile);}
void ui_text(uint8_t x,uint8_t y,const char *s) {while(*s) ui_cell(x++,y,(uint8_t)*s++-32u);}
/* On Color the header is the logo, drawn from VRAM bank 1; on monochrome
   it is the name in the shared font. */
static void logo(void) {
 VBK_REG=1;fill_bkg_rect(0,0,20,3,0x09);VBK_REG=0;set_bkg_tiles(0,0,20,3,bb_logo_map);
}
void ui_clear(void) {
 uint8_t y;
 /* The heading stays resident while the body is redrawn: clearing its map
    cells would expose a blank header for several LCD frames. A full-screen
    test may have drawn over it, so the logo is put back first. */
 if(_cpu==CGB_TYPE)logo();
 for(y=3;y!=18;++y) fill_bkg_rect(0,y,20,1,0);
 if(_cpu==CGB_TYPE) {VBK_REG=1;fill_bkg_rect(0,3,20,15,0);VBK_REG=0;}
}
void ui_box(uint8_t top,uint8_t bottom) {
 uint8_t y;
 fill_bkg_rect(1,top,18,1,(UI_CHROME+0));fill_bkg_rect(1,bottom,18,1,(UI_CHROME+0));
 ui_cell(0,top,(UI_CHROME+2));ui_cell(19,top,(UI_CHROME+3));ui_cell(0,bottom,(UI_CHROME+4));ui_cell(19,bottom,(UI_CHROME+5));
 for(y=top+1;y<bottom;++y) {ui_cell(0,y,(UI_CHROME+1));ui_cell(19,y,(UI_CHROME+1));}
}
void ui_header(void) {
 if(_cpu==CGB_TYPE){logo();VBK_REG=1;fill_bkg_rect(0,16,20,2,2);VBK_REG=0;return;}
 fill_bkg_rect(0,0,20,1,0);fill_bkg_rect(0,2,20,1,0);fill_bkg_rect(0,1,2,1,0);fill_bkg_rect(17,1,3,1,0);
 ui_text(2,1,BRAND_NAME);
}
/* A full-screen view draws over the header. Put it back while the view still
   shows, so the cover never rises over a header from the view. */
static void restore_header(void) {
 if(!bb_header_dirty)return;
 bb_header_dirty=0;
 /* Starting in VBlank, the writes finish before the beam reaches the header. */
 vsync();
 /* The ramp pattern replaces palette 1, which the logo uses. */
 if(_cpu==CGB_TYPE){set_bkg_palette(1,1,breakfast+4);logo();}else ui_header();
}
void ui_init(void) {
 ++ui_revision;
 uint8_t i;
 restore_header();
 SHOW_BKG;SCX_REG=SCY_REG=0;VBK_REG=0;LCDC_REG|=0x10u;
 /* Both take effect in one VBlank, so no sprite leaves its screen early. */
 ui_cover();HIDE_SPRITES;
 if(!bb_raw_rumble)for(i=0;i!=40;++i)move_sprite(i,0,0);
 if(_cpu==CGB_TYPE) set_bkg_palette(0,4,breakfast);
 BGP_REG=0xe4;
 /* Reloading unchanged tiles keeps the body blank for frames, so only what
    was overwritten is restored. */
 ui_clear();
 if(bb_tiles_dirty&UI_TILES_ALL){set_bkg_data(0,UI_FONT_COUNT,bb_font);set_bkg_data(UI_CHROME,11,bb_chrome);set_bkg_data(UI_PASS,3,bb_probes);}
 else if(bb_tiles_dirty){for(i=0;i!=sizeof(label_slots);++i)set_bkg_data(label_slots[i],1,bb_font+label_slots[i]*16u);set_bkg_data(UI_FOCUS_EXTRA,4,bb_font+UI_FOCUS_EXTRA*16u);}
 bb_tiles_dirty=0;
 ui_header();ui_scene_reset();DISPLAY_ON;
}
static const uint8_t blank_tile[16];
static void menu_label(uint8_t item,const char *label,uint8_t *borrowed) {
 uint8_t count=strlen(label),x=(item&1u?10u:0u)+(10u-count)/2u,y=(item&2u)?15:9,i,r,tile[16];
 if(!(count&1u)){ui_text(x,y,label);return;}
 for(i=0;i<=count;++i){
  /* Row pointers keep the per-row work to a shift and an OR. */
  {const uint8_t *l=i?bb_font+((uint16_t)((uint8_t)label[i-1]-32u)<<4):blank_tile,*rt=i<count?bb_font+((uint16_t)((uint8_t)label[i]-32u)<<4):blank_tile;
   for(r=0;r<16;++r)tile[r]=(uint8_t)(l[r]<<4)|(rt[r]>>4);}
  set_bkg_data(label_slots[*borrowed],1,tile);bb_tiles_dirty|=UI_TILES_BORROWED;ui_cell(x+i,y,label_slots[*borrowed]);++*borrowed;
 }
}
static void browser(uint8_t fresh) {
 uint8_t i,at,borrowed=0,group=selected_test/4u,scene=group?group+4u:0;
 if(fresh)ui_init();
 ui_scene(scene,(uint8_t)(bb_frame()/12u)&3u);
 for(i=0;i<4;++i){
  at=group*4u+i;if(at>=CARDS)continue;if(fresh)menu_label(i,cards[at].label,&borrowed);
 }
 ui_focus(selected_test&3u,fresh);
 if(fresh){
  fill_bkg_rect(0,17,20,1,0);ui_text(1,17,"v" BB_VERSION);ui_text(13,17,group==3?"4 of 4":group==2?"3 of 4":group==1?"2 of 4":"1 of 4");
  /* A redraw outlasts one animation pose, so show the current one when uncovering. */
  ui_scene(scene,(uint8_t)(bb_frame()/12u)&3u);ui_reveal();
 }
}

/* Every test shares the font and frame tiles, so the modal only borrows map cells. */
uint8_t bb_exit(void) NONBANKED {
 uint8_t keys,previous=0,choice=0,x,sprites,quiet=0;const bb_keep_t *keep=bb_keep;
 bb_keys=joypad();
 if(!bb_leave())return 0;
 /* The way out has moved settings, and the buffer that kept them is needed here. */
 if(bb_code)bb_settings(1);
 bb_keep=0;
 VBK_REG=0;get_bkg_tiles(0,0,20,18,saved_tiles);
 if(_cpu==CGB_TYPE) {
  VBK_REG=1;get_bkg_tiles(0,0,20,18,saved_attrs);VBK_REG=0;
 }
 /* From here the writes run down the screen ahead of the display, so no frame
    shows part of the dialog. */
 vsync();sprites=LCDC_REG&2u;HIDE_SPRITES;
 if(_cpu==CGB_TYPE) {
  for(x=0;x<8;++x) { BCPS_REG=56u+x; ((uint8_t *)saved_palette)[x]=BCPD_REG; }
  set_bkg_palette(7,1,breakfast);
  VBK_REG=1;fill_bkg_rect(1,5,18,8,7);VBK_REG=0;
 }
 fill_bkg_rect(1,5,18,8,0);
 fill_bkg_rect(2,5,16,1,UI_CHROME+0);ui_cell(1,5,(UI_CHROME+2));ui_cell(18,5,(UI_CHROME+3));
 fill_bkg_rect(1,6,1,6,UI_CHROME+1);fill_bkg_rect(18,6,1,6,UI_CHROME+1);ui_cell(3,6,UI_CURSOR);
 {const char *s="Continue";x=5;while(*s)ui_cell(x++,6,(uint8_t)*s++-32u);}
 {const char *s="Test menu";x=5;while(*s)ui_cell(x++,8,(uint8_t)*s++-32u);}
 /* The way out needs only the D-pad, so the dialog takes an answer from it. */
 ui_text(3,11,"A or Right");
 fill_bkg_rect(2,12,16,1,UI_CHROME+0);ui_cell(1,12,(UI_CHROME+4));ui_cell(18,12,(UI_CHROME+5));
 ui_release();
 for(;;) {
  ui_cell(3,6,choice?0:UI_CURSOR);ui_cell(3,8,choice?UI_CURSOR:0);
  vsync();keys=joypad();
  if((keys&~previous)&(J_UP|J_DOWN))choice^=1;
  if((keys&~previous)&J_B){choice=0;break;}
  if((keys&~previous)&(J_A|J_START))break;
  /* Rolling on over the D-pad after the last press must not answer. */
  if(keys==J_RIGHT && quiet==20u)break;
  if(keys&~(J_UP|J_DOWN))quiet=0;else if(quiet!=20u)++quiet;
  previous=keys;
 }
 ui_release();vsync();
 if(_cpu==CGB_TYPE){set_bkg_palette(7,1,saved_palette);VBK_REG=1;set_bkg_tiles(0,5,20,8,saved_attrs+100);VBK_REG=0;}
 set_bkg_tiles(0,5,20,8,saved_tiles+100);
 if(sprites)SHOW_SPRITES;
 bb_keys=0;bb_code=bb_step=0;bb_keep=keep;return choice;
}

/* The assembly program's state starts here. Bytes 0 to 5 and 24 to 30 are the
   settings and the pattern, kept until the console is off; the rest belongs to
   one run. */
#define RUMBLE_STATE ((uint8_t *)0xc000u)
static uint8_t rumble_kept[13],rumble_seen;
static const bb_keep_t rumble_keeps[]={{(uint8_t *)0xC000,6},{(uint8_t *)0xC018,7},{0,0}};
void rumble_recall(void) NONBANKED {
 if(rumble_seen){memcpy(RUMBLE_STATE,rumble_kept,6);memcpy(RUMBLE_STATE+24,rumble_kept+6,7);}
}
/* The assembly diagnostic polls its timer with interrupts disabled. */
uint8_t rumble_gate(void) NONBANKED {
 uint8_t leave;
 set_interrupts(VBL_IFLAG);enable_interrupts();
 leave=bb_exit();
 if(leave){memcpy(rumble_kept,RUMBLE_STATE,6);memcpy(rumble_kept+6,RUMBLE_STATE+24,7);rumble_seen=1;}
 disable_interrupts();IE_REG=0;
 return leave;
}
/* Called on every pass of its idle loop, never while the motor is timed: keeps
   the stuck buttons up to date and follows the D-pad's way out. */
uint8_t rumble_poll(void) NONBANKED {
 static uint8_t passes;
 joypad();
#ifdef BB_RUMBLE
 if(++passes==128u){passes=0;rumble_hint();}
#endif
 return bb_code;
}
void rumble_draw_gate(void) NONBANKED {
 set_interrupts(VBL_IFLAG);enable_interrupts();rumble_view();disable_interrupts();IE_REG=0;
}
#ifdef BB_RUMBLE
/* The assembly program may load its own tiles, so restore every UI tile around it. */
static void rumble_run(void) {
 bb_tiles_dirty=UI_TILES_ALL;rumble_ui_reset();bb_raw_rumble=bb_ask=1;bb_keep=rumble_keeps;
 SWITCH_ROM(3);
 ((void (*)(void))0x4000u)();
 bb_raw_rumble=0;bb_tiles_dirty=UI_TILES_ALL;TAC_REG=0;SC_REG=0;
 *(volatile uint8_t *)0x4000u=0;
 set_interrupts(VBL_IFLAG);enable_interrupts();
 SWITCH_ROM(1);
}
#endif
static void run_test(void) {
 switch(cards[selected_test].test){
 case T_PLATFORM:platform_run();break;
 case T_REPORT:report_run();break;
 case T_LINK:link_run();break;
#if defined(BB_MBC3)
 case T_OWN:rtc_run();break;
#elif defined(BB_RUMBLE)
 case T_OWN:rumble_run();break;
#endif
 case T_AUDIO:audio_run();break;
 case T_BUTTONS:buttons_run();break;
 case T_DISPLAY:display_run();break;
 case T_SRAM:sram_run();break;
 case T_BURN:burn_run();break;
#ifndef BB_MBC3
 case T_LED:led_run();break;
#endif
 case T_IR:ir_run();break;
 case T_FLICKER:flicker_run();break;
 case T_PRINTER:printer_run();break;
#ifdef BB_LARGE
 case T_LARGE:large_run();break;
#endif
 default:slowdown_run();
 }
}
void main(void) {
 /* A button that is down already, stuck or still held, opens nothing until it
    has been let go. */
 uint8_t keys,previous=255,pressed,phase=255,last_group=0;
 NR52_REG=0;
 /* Nothing else writes tile data to VRAM bank 1, so the logo loads once.
    Without a boot ROM the LCD starts with $9000 tile addressing, so select
    $8000 first or the tiles land where the map never reads them. */
 LCDC_REG|=0x10u;
 /* The LCD stays off until the first screen is drawn, so none of it shows
    half done. ui_init() turns it on. */
 if(LCDC_REG&0x80u)DISPLAY_OFF;
 if(_cpu==CGB_TYPE){set_bkg_palette(0,4,breakfast);VBK_REG=1;set_bkg_data(0,BB_LOGO_TILES,bb_logo_tiles);VBK_REG=0;}
 browser(1);
#ifdef BB_AUTORUN
 selected_test=BB_AUTORUN;
 run_test();
 browser(1);
#endif
 for(;;) {
  vsync();keys=joypad();pressed=keys&~previous;previous=keys;
  if(pressed&(J_UP|J_DOWN)){if(pressed&J_DOWN){selected_test+=2u;if(selected_test>=CARDS)selected_test&=1u;}else selected_test=selected_test>=2u?selected_test-2u:selected_test+((CARDS-1u-selected_test)&~1u);browser((selected_test/4u)!=last_group);}
  if(pressed&(J_LEFT|J_RIGHT)) {
   selected_test=(selected_test+((pressed&J_RIGHT)?1u:CARDS-1u))%CARDS;
   browser((selected_test/4u)!=last_group);
  }
  last_group=selected_test/4u;
  if(phase!=((uint8_t)(bb_frame()/12u)&3u)){phase=(uint8_t)(bb_frame()/12u)&3u;browser(0);}
  /* Start opens a card too, for a console whose A is dead or stuck. */
  if(pressed&(J_A|J_START)) {
   ui_release();NR52_REG=0;
   bb_ask=bb_code=bb_step=0;run_test();bb_ask=1;bb_leaving=0;bb_keep=0;
   NR52_REG=0;browser(1);previous=255;
  }
 }
}
