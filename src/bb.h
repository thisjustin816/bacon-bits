#ifndef BB_H
#define BB_H
#include <gb/gb.h>
#include <gb/cgb.h>
/* Every screen polls input only after it is fully drawn, so the first poll
   uncovers a screen that ui_init hid while it was rebuilt. */
uint8_t bb_joypad(void) NONBANKED;
#define joypad() bb_joypad()
#define UI_FONT_COUNT 96
#define UI_CHROME 96
#define UI_CURSOR 103
#define UI_EMPTY 105
#define UI_PASS 107
#define UI_FAIL 108
#define UI_ACTIVE 109
#define UI_LINK_BALL 110
#define UI_LINK_RING 111
#define UI_ART 112
/* Buttons' A, B, Select and Start follow the live D-pad's tiles; Platform's port
   marks with a wire leg follow its scene. */
#define UI_FACES 149
#define UI_STEMS 156
#define UI_FOCUS 232
#define UI_FOCUS_EXTRA 61
/* Screen rows: the box's top border holds the title, fields start below a
   blank row, the bottom border holds the status, and one detail line sits
   under the box. The row between is blank, or names the version on a result
   with no room for it elsewhere. */
#define UI_TOP 4
#define UI_FIELD 6
#define UI_BOTTOM 15
#define UI_SPARE 16
#define UI_DETAIL 17
/* Bit 3 of the bank register drives the motor on a rumble cartridge, so only
   the 128 KiB release may use it to pick a save bank. */
#if defined(BB_MBC3)
#define BB_RAM_BANKS 4
#elif defined(BB_SRAM128)
#define BB_RAM_BANKS 16
#else
#define BB_RAM_BANKS 8
#define BB_RUMBLE
#endif
/* The program fills eight banks. A large release adds banks of test data that
   tools/large.py writes after the link. */
#ifndef BB_ROM_BANKS
#define BB_ROM_BANKS 8
#endif
#if BB_ROM_BANKS>8
#define BB_LARGE
#endif
/* bb_exit opens the return dialog when bb_leave says that someone asked for it. */
uint8_t bb_exit(void) NONBANKED;
uint8_t bb_leave(void) NONBANKED;
extern uint8_t bb_raw,bb_stuck,bb_watch,bb_ask,bb_code,bb_leaving;
/* How much of the way out has been entered. A screen that changes by itself, or
   by anything but the D-pad, sets it back to 0. */
extern uint8_t bb_step;
/* What the D-pad can change in the open test, ending with a size of 0. The way
   out puts these back as they were before its first press. */
typedef struct {uint8_t *at;uint8_t size;} bb_keep_t;
#define KEEP(x) {(uint8_t *)&(x),sizeof(x)}
extern const bb_keep_t *bb_keep;
void bb_settings(uint8_t back) NONBANKED;
/* Counts a direction that a test saw between two readings of the pad. */
void bb_tap(uint8_t pad) NONBANKED;
void platform_run(void) BANKED;
void link_run(void) BANKED;
void audio_run(void) BANKED;
void buttons_run(void) BANKED;
void display_run(void) BANKED;
void flicker_run(void) BANKED;
void sram_run(void) BANKED;
void burn_run(void) BANKED;
void slowdown_run(void) BANKED;
void report_run(void) BANKED;
/* Burn In's scratch test, Slowdown's run state and Cart report's readings,
   which never run at once. */
extern uint8_t bb_shared[256];
char *ui_decimal(char *out,uint32_t n);
uint8_t ui_number(uint8_t x,uint8_t y,uint32_t n);
void ui_pad(uint8_t x,uint8_t y,const char *s,uint8_t width);
void ui_count(uint8_t x,uint8_t y,uint32_t n,uint8_t width);
void ui_release(void);
uint8_t ui_repeat(uint8_t key,uint8_t number);
void ui_line(uint8_t y,const char *text);
void ui_screen(const char *title,const char *page);
void ui_frame(uint8_t bottom,const char *title,const char *page);
void ui_field(uint8_t row,const char *label,const char *value,uint8_t selected);
void ui_value(uint8_t row,const char *label,uint32_t value,uint8_t selected);
void ui_beam(uint8_t y);
void ui_status(const char *text);
void ui_corner(const char *text);
/* Ends row y with the version, so that a photo of a result names it. */
void ui_version(uint8_t y);
extern const char bb_version[];
/* How Yes is answered: a write to the cartridge takes a steady press of A or
   Start and says so on the bottom line, anything else takes a tap. */
#define WRITES "Hold A or Start"
#define HARMLESS ""
uint8_t ui_confirm(const char *message,const char *note,const char *more,const char *hold);
uint8_t ui_presets(const char *title,const char *const *names,const char *const *notes,uint8_t seen);
uint8_t bb_rom_same(uint16_t bank,uint8_t own) NONBANKED;
#ifdef BB_LARGE
uint16_t bb_large_page(uint16_t bank,uint8_t page,uint16_t crc) NONBANKED;
uint16_t bb_large_tag(uint16_t bank,uint16_t offset) NONBANKED;
void large_run(void) BANKED;
#endif
uint16_t bb_rom_page(uint8_t bank,uint8_t page,uint16_t crc) NONBANKED;
uint16_t bb_rom_crc(uint8_t bank,uint16_t offset,uint16_t count,uint16_t crc) NONBANKED;
void bb_cpu(uint8_t fast) NONBANKED;
uint16_t bb_frame(void) NONBANKED;
extern uint8_t bb_ram_bank,bb_rumble_bit;
void bb_rumble_start(uint8_t frames) NONBANKED;
void bb_rumble_stop(void) NONBANKED;
extern uint8_t selected_test,bb_keys,bb_fast;
extern const unsigned char bb_font[];
extern const unsigned char bb_stems[];
void ui_init(void);
void ui_clear(void);
void ui_text(uint8_t x,uint8_t y,const char *s);
void ui_box(uint8_t top,uint8_t bottom);
void ui_cell(uint8_t x,uint8_t y,uint8_t tile);
void ui_header(void);
extern uint16_t ui_revision;
/* Tiles ui_init must reload: every UI tile, or only the font slots the browser borrows. */
#define UI_TILES_BORROWED 1u
#define UI_TILES_ALL 2u
extern uint8_t bb_tiles_dirty;
extern uint8_t saved_tiles[360];
/* Set when the window map (9C00) holds something other than the blank cover. */
extern uint8_t bb_cover_dirty,bb_header_dirty;
void ui_reveal(void) NONBANKED;
void ui_cover(void) NONBANKED;
uint8_t ui_page(const char *title,const char *page,uint8_t key);
void ui_hardware(uint8_t scene,uint8_t frame) BANKED;
void rtc_run(void) BANKED;
void rtc_read(uint8_t latch) BANKED;
uint8_t rtc_probe(void) BANKED;
extern uint8_t rtc_data[5];
uint16_t burn_reference(uint8_t bank) BANKED;
void led_run(void) BANKED;
void ir_run(void) BANKED;
void printer_run(void) BANKED;
void rumble_view(void) BANKED;
void rumble_hint(void) BANKED;
void rumble_ui_reset(void) BANKED;
void ui_scene(uint8_t scene,uint8_t frame) BANKED;
void ui_scene_part(uint8_t frame,uint8_t x,uint8_t y,uint8_t w,uint8_t h) BANKED;
void ui_scene_reset(void) BANKED;
void ui_scene_border(uint8_t item) BANKED;
void ui_focus(uint8_t item,uint8_t fresh) BANKED;
void ui_scene_redraw(void) BANKED;
#endif
