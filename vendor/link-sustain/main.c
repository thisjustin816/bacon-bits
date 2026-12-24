#include <gb/gb.h>
#include <gb/cgb.h>
#include <gbdk/font.h>
#include <stdio.h>
#include <string.h>
#include "protocol.h"
#include "stress.h"

#define TX_BUFFERS 8u
#define TX_MASK (TX_BUFFERS - 1u)

/* No send_byte()/receive_byte(): their default ISR owns SB/SC. */
volatile uint8_t running, host = 1, fast, done;
volatile uint8_t tx[TX_BUFFERS][PACKET_SIZE], ready[TX_BUFFERS], active, txpos;
volatile uint8_t ring[128], wr, rd;
volatile uint16_t overflow, underrun;
/* Custom pacing: bytes per frame (0 sends without waiting for a frame), an
   idle after each byte as an index into idle_ticks, and an index into
   masked_lines for the scanlines run each frame with interrupts off. The
   presets keep their own fixed pacing. */
uint8_t burst_len = 4, idle_step = 6, masked_step;
uint8_t rate_mode = 1, frozen, lost, have_seq, window[16], candidate[16], window_len, window_pos;
uint32_t next_tx, expected, good, crc_errors, seq_errors, data_errors, dropouts, rejected;
uint8_t ff_run;
uint32_t timeouts, first_sec, first_seq, first_wanted_seq, elapsed_seconds, second_phase;
uint16_t old_time, last_draw, first_expected_crc, first_received_crc;
uint8_t first_code, first_kind, first_got_kind, first_test_mismatch;
uint16_t first_wanted_epoch, first_got_epoch, first_wanted_hash, first_got_hash;
/* The state when the first failure opened, kept until the next test starts.
   snap_regs holds SB, SC, IF, IE, KEY1 and LY, read one after another.
   snap_pending is 0, 1 for a host waiting for an ack of snap_command, or 2
   for a peer holding a scene reply. snap_bytes is the rejected packet. */
uint8_t snap_regs[6], snap_wr, snap_rd, snap_active, snap_txpos, snap_pending, snap_command;
uint8_t snap_host, snap_rate, snap_burst, snap_idle, snap_masked, snap_rejected, snap_bytes[16];
uint8_t profile = 4, double_cpu, page, waiting, deadline_latched, scene_pending;
uint8_t pending_payload[6], outgoing_payload[6];
stress_state simulation;
uint16_t scene_started, last_load;
/* Intervals that can outlast sys_time's 18-minute wrap use the 32-bit clock. */
uint32_t clock_frames, last_good, wait_started, max_reply, max_gap, max_recovery;
uint16_t clock_seen;
/* The run clock, elapsed_seconds, when each maximum was recorded and when the
   first reply went over budget. near_replies counts accepted replies longer
   than 75% of the budget; the last NEAR_KEPT of them are kept in a ring, their
   frames capped at 65535. */
#define NEAR_KEPT 4u
uint32_t max_reply_sec, max_gap_sec, max_recovery_sec, first_late_sec;
uint32_t near_replies, near_sec[NEAR_KEPT];
uint16_t near_frames[NEAR_KEPT];
uint8_t near_next;
uint32_t pending_sequence;
uint32_t updates, barriers, state_errors, barrier_errors, epoch_errors, deadlines, stale_replies;
volatile uint16_t busy_checksum;
const uint8_t ball_tiles[16] = {0,0,0x18,0x18,0x3c,0x3c,0x3c,0x3c,0x18,0x18,0,0,0,0,0,0};
const uint8_t frame_tiles[96] = {
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1f, 0x1f, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xf0, 0xf0, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10,
    0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1f, 0x1f, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0xf0, 0xf0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
};
const uint8_t punctuation_tiles[96] = {
    0x00, 0x00, 0x08, 0x08, 0x08, 0x08, 0x3e, 0x3e, 0x08, 0x08, 0x08, 0x08, 0x00, 0x00, 0x00, 0x00,
    0x02, 0x02, 0x04, 0x04, 0x08, 0x08, 0x10, 0x10, 0x20, 0x20, 0x40, 0x40, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x20, 0x20, 0x10, 0x10, 0x08, 0x08, 0x10, 0x10, 0x20, 0x20, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x3e, 0x3e, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x18, 0x18, 0x18, 0x18,
    0x00, 0x00, 0x00, 0x00, 0x18, 0x18, 0x18, 0x18, 0x00, 0x00, 0x18, 0x18, 0x18, 0x18, 0x00, 0x00
};
const uint8_t ui_tiles[128] = {
    0x00, 0x00, 0x20, 0x20, 0x30, 0x30, 0x38, 0x38, 0x3c, 0x3c, 0x38, 0x38, 0x30, 0x30, 0x20, 0x20,
    0x00, 0x00, 0x04, 0x04, 0x0c, 0x0c, 0x1c, 0x1c, 0x3c, 0x3c, 0x1c, 0x1c, 0x0c, 0x0c, 0x04, 0x04,
    0x00, 0x00, 0x01, 0x01, 0x02, 0x02, 0x84, 0x84, 0x48, 0x48, 0x30, 0x30, 0x10, 0x10, 0x00, 0x00,
    0x00, 0x00, 0x42, 0x42, 0x24, 0x24, 0x18, 0x18, 0x18, 0x18, 0x24, 0x24, 0x42, 0x42, 0x00, 0x00,
    0x00, 0x00, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0xff, 0x00, 0x00,
    0x00, 0x00, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x3c, 0x3c, 0x7e, 0x7e, 0x7e, 0x7e, 0x3c, 0x3c, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x3c, 0x3c, 0x42, 0x42, 0x42, 0x42, 0x3c, 0x3c, 0x00, 0x00, 0x00, 0x00
};
const char *modes[] = {"1 BYTE/FRAME", "4 BYTE BURST", "CONTINUOUS", "CUSTOM"};
const char *profiles[] = {"SUSTAIN", "SCENE WAIT", "UNEQUAL LOAD", "SHARED BALL", "ALL STRESS"};
const char *failures[] = {"NONE", "CRC/FRAME", "ROLE OR TEST", "PAYLOAD", "SEQUENCE", "NO SYNC", "RX OVERRUN", "TX UNDERRUN", "SERIAL HANG", "BAD STATE", "BAD BARRIER", "UPDATE ORDER"};

/* A VBlank must not split the two-byte timer read. */
uint16_t frame_now(void) {
    uint16_t result;
    CRITICAL { result = sys_time; }
    return result;
}

/* sys_time wraps every 65536 frames. service() advances this clock on every
   frame it sees while a test runs, so each step is small and the sum never
   wraps in a soak, whether or not packets flow. */
uint32_t frames_at(uint16_t now) {
    clock_frames += (uint16_t)(now - clock_seen);
    clock_seen = now;
    return clock_frames;
}
uint32_t frames(void) { return frames_at(frame_now()); }

void serial_isr(void) {
    uint8_t n;
    if (!running) return;
    n = (wr + 1u) & 127u;
    if (n == rd) ++overflow;
    else { ring[wr] = SB_REG; wr = n; }
    if (++txpos == PACKET_SIZE) {
        txpos = 0;
        n = (active + 1u) & TX_MASK;
        if (ready[n]) {
            ready[active] = 0;
            active = n;
        } else ++underrun;
    }
    SB_REG = tx[active][txpos];
    if (!host) SC_REG = 0x80u | (fast ? 2u : 0u);
    done = 1;
}

/* The NO SYNC before the first packet is the wait for the other console; a real error replaces it. */
uint8_t first_error_open(void) { return !first_code || (first_code == 5 && !good); }

uint8_t burst(void);
uint16_t reply_budget(void);
void latch(uint8_t code, uint32_t seq) {
    if (first_error_open() && code != first_code) {
        first_code = code;
        first_sec = elapsed_seconds;
        first_wanted_seq = expected;
        first_seq = seq;
        CRITICAL {
            snap_regs[0] = SB_REG; snap_regs[1] = SC_REG; snap_regs[2] = IF_REG;
            snap_regs[3] = IE_REG; snap_regs[4] = KEY1_REG; snap_regs[5] = LY_REG;
            snap_wr = wr; snap_rd = rd; snap_active = active; snap_txpos = txpos;
        }
        snap_pending = host ? (waiting ? 1u : 0u) : (scene_pending ? 2u : 0u);
        snap_command = simulation.command;
        snap_host = host; snap_rate = rate_mode; snap_burst = burst();
        snap_idle = idle_step; snap_masked = masked_step;
        /* Codes 1 to 3 reject the packet in candidate. */
        snap_rejected = code <= 3u;
        if (snap_rejected) memcpy(snap_bytes, candidate, 16); else memset(snap_bytes, 0, 16);
    }
}

void make_packet(uint8_t *p, uint32_t sequence) {
    if (!profile) packet_make(p, sequence, host ? 1u : 2u);
    else {
        stress_payload(&simulation, profile, !host, outgoing_payload);
        stress_packet(p, sequence, host ? 1u : 2u, outgoing_payload);
    }
}

void accept_update(const uint8_t *payload, uint32_t sequence) {
    uint8_t result;
    uint32_t duration;
    stress_state wanted;
    if (host && !waiting) return;
    result = stress_accept(&simulation, profile, host, payload);
    if (result == STRESS_ACCEPT) {
        if (simulation.command == STRESS_SCENE) ++barriers; else ++updates;
        if (host) {
            duration = frames() - wait_started;
            if (duration > max_reply) { max_reply = duration; max_reply_sec = elapsed_seconds; }
            if (duration * 4u > reply_budget() * 3u) {
                ++near_replies;
                near_sec[near_next] = elapsed_seconds; near_frames[near_next] = duration > 65535ul ? 65535u : (uint16_t)duration;
                near_next = (near_next + 1u) % NEAR_KEPT;
            }
            waiting = 0;
        }
    } else if (result == STRESS_STALE) {
        if (host) ++stale_replies;
    } else {
        if (!first_code) {
            wanted = simulation;
            if (!host && (payload[1] | ((uint16_t)payload[2] << 8)) != simulation.epoch)
                stress_next(&wanted, profile);
            first_wanted_epoch = wanted.epoch;
            first_got_epoch = payload[1] | ((uint16_t)payload[2] << 8);
            first_wanted_hash = stress_hash(&wanted);
            first_got_hash = payload[3] | ((uint16_t)payload[4] << 8);
            first_test_mismatch = payload[5] != profile;
            first_kind = first_test_mismatch ? profile : (wanted.command | (host ? STRESS_ACK : 0));
            first_got_kind = first_test_mismatch ? payload[5] : payload[0];
        }
        if (result == STRESS_STATE_ERROR) { ++state_errors; latch(9, sequence); }
        else if (result == STRESS_COMMAND_ERROR) { ++barrier_errors; latch(10, sequence); }
        else { ++epoch_errors; latch(11, sequence); }
    }
}

void stress_receive(const uint8_t *payload, uint32_t sequence) {
    uint16_t epoch = payload[1] | ((uint16_t)payload[2] << 8);
    uint8_t i;
    /* A loading peer keeps sending its old reply until this barrier is ready. */
    if (!host && payload[0] == STRESS_SCENE && payload[5] == profile
        && epoch == (uint16_t)(simulation.epoch + 1u)) {
        if (!scene_pending) {
            for (i = 0; i != 6; ++i) pending_payload[i] = payload[i];
            scene_started = frame_now(); pending_sequence = sequence; scene_pending = 1;
        }
        return;
    }
    accept_update(payload, sequence);
}

/* Bytes sent before the host waits for the next frame; 0 never waits. */
uint8_t burst(void) { return rate_mode == 0 ? 1u : rate_mode == 1 ? 4u : rate_mode == 2 ? 0u : burst_len; }
/* DIV ticks at normal speed, 61 us each: 0 us up to about 4 ms. */
const uint8_t idle_ticks[8] = {0, 1, 2, 4, 8, 16, 33, 66};
const uint16_t idle_us[8] = {0, 61, 122, 244, 488, 977, 2014, 4028};
const uint8_t masked_lines[8] = {0, 1, 2, 4, 8, 16, 32, 64};
uint16_t reply_budget(void) {
    uint8_t n;
    if (rate_mode != 3) return rate_mode == 0 ? 360u : (rate_mode == 1 ? 120u : 60u);
    n = burst();
    return !n ? 60u : n == 1 ? 360u : n < 8 ? 480u / n : 60u;
}

/* Reading the frame count here costs less than taking service()'s reading as
   a second argument, which goes on the stack and slows Full pacing about 2%. */
void stress_service(uint8_t ticked) {
    uint16_t now = frame_now();
    if (scene_pending && (uint16_t)(now - scene_started) >= 6u) {
        scene_pending = 0; accept_update(pending_payload, pending_sequence);
    }
    if (ticked && good && host && waiting && !deadline_latched && clock_frames - wait_started > reply_budget()) {
        if (!deadlines) first_late_sec = elapsed_seconds;
        ++deadlines; deadline_latched = 1;
    }
}

void begin_update(void) {
    if (!profile || !host || waiting) return;
    stress_next(&simulation, profile);
    waiting = 1; deadline_latched = 0; wait_started = frames();
}

/* Packet n always takes slot n % TX_BUFFERS, which keeps seven packets ahead so
   a redraw or bad-frame scan has headroom. A search for a free slot from active
   would send two packets in the wrong order when the interrupt moves active on
   during the search. */
void refill(void) {
    uint8_t b = (uint8_t)next_tx & TX_MASK;
    if (ready[b]) return;
    make_packet((uint8_t *)tx[b], next_tx++);
    ready[b] = 1;
}

/* Interrupts off for masked_lines scanlines, once a frame: the serial
   interrupt waits, so a peer cannot re-arm until it ends. Under a frame,
   so at most one VBlank interrupt is late. */
void masked_workload(void) {
    static uint16_t masked_frame;
    uint8_t start, line;
    uint8_t lines = masked_lines[masked_step];
    if (!lines || !(LCDC_REG & 0x80u) || frame_now() == masked_frame) return;
    masked_frame = frame_now();
    CRITICAL {
        start = LY_REG;
        do { line = LY_REG; } while ((uint8_t)(line >= start ? line - start : line + 154u - start) < lines);
    }
}

void workload(void) {
    uint16_t started;
    uint8_t i;
    if ((profile != 2 && profile != 4) || (simulation.epoch & 7u)
        || simulation.epoch == last_load || (!!(simulation.epoch & 8u) != !!host)) return;
    last_load = simulation.epoch;
    for (i = 0; i != TX_BUFFERS - 1u; ++i) refill();
    started = frame_now();
    /* Interrupts stay enabled while main-thread work occupies three frames. */
    while ((uint16_t)(frame_now() - started) < 3u)
        busy_checksum = busy_checksum * 33u + 17u;
}

void receive(void) {
    uint8_t b, code, i;
    uint32_t seq;
    while (rd != wr) {
        b = ring[rd]; rd = (rd + 1u) & 127u;
        /* An end that is not driving the wire reads as $FF. A packet holds
           its header, so 16 in a row is a dropout, counted once per run. A
           host started before its peer reads $FF while it waits, so count
           only after the first packet. */
        if (b != 0xffu) ff_run = 0;
        else if (ff_run != 16u && ++ff_run == 16u && good) ++dropouts;
        /* O(1) work for non-frames, including a floating/all-FF cable. */
        window[window_pos] = b; window_pos = (window_pos + 1u) & 15u;
        if (window_len < 16) ++window_len;
        if (window_len != 16 || window[window_pos] != 0xd3
            || window[(window_pos + 1u) & 15u] != 0x91) continue;
        for (i = 0; i != 16; ++i) candidate[i] = window[(window_pos + i) & 15u];
        seq = 0;
        code = profile ? stress_packet_check(candidate, host ? 2u : 1u, &seq)
            : packet_check(candidate, host ? 2u : 1u, &seq);
        if (code) {
            if (code == 1) ++crc_errors; else ++data_errors;
            ++rejected;
            if (first_error_open()) {
                first_expected_crc = packet_crc(candidate, 13);
                first_received_crc = candidate[13] | ((uint16_t)candidate[14] << 8);
                seq = (uint32_t)candidate[3] | ((uint32_t)candidate[4] << 8)
                    | ((uint32_t)candidate[5] << 16) | ((uint32_t)candidate[6] << 24);
            }
            latch(code, seq);
            /* Slide after a failure; insertion/deletion can recover framing. */
        } else {
            /* A packet already counted as rejected is not missing too, so SEQ
               counts only the packets that vanished without a rejection. */
            if (have_seq && seq != expected && seq - expected > rejected) { ++seq_errors; latch(4, seq); }
            expected = seq + 1u; have_seq = 1; rejected = 0;
            {
                uint32_t now = frames(), gap = now - last_good;
                if (good && gap > max_gap) { max_gap = gap; max_gap_sec = elapsed_seconds; }
                if (good && lost && gap > max_recovery) { max_recovery = gap; max_recovery_sec = elapsed_seconds; }
                if (!good && (!first_code || first_code == 5)) {
                    /* The wait for the other console is no part of the run, so
                       the run clock and the first reply start here. */
                    first_code = 0; wait_started = now;
                    elapsed_seconds = 0; second_phase = 0;
                }
                ++good; last_good = now; lost = 0;
            }
            if (profile) stress_receive(candidate + 7, seq);
            window_len = window_pos = 0;
        }
    }
}

/* service() runs many times a frame while a byte is in flight, so the 32-bit
   clock and the checks on it, which change only when a frame passes, wait for
   one. */
void service(void) {
    uint16_t now = frame_now();
    uint8_t ticked = now != old_time;
    if (ticked) frames_at(now);
    /* 70224 CPU cycles per frame; divide both clock constants by 16. */
    second_phase += (uint32_t)(uint16_t)(now - old_time) * 4389u;
    old_time = now;
    while (second_phase >= 262144ul) { second_phase -= 262144ul; ++elapsed_seconds; }
    refill(); receive();
    if (profile) stress_service(ticked);
    if (overflow) latch(6, expected);
    if (underrun) latch(7, expected);
    if (ticked && !lost && clock_frames - last_good >= 120u) {
        /* Before the first packet this is the wait for the other console,
           not a gap; the first packet clears it. */
        lost = 1; if (good) ++timeouts; latch(5, expected);
    }
}

/* Direct tile rows keep UI work out of the serial re-arm path. */
#define PASS_SECONDS 600u
#define T_CURSOR 230u
#define T_LARROW 231u
#define T_CHECK 232u
#define T_CROSS 233u
#define T_BAR_OFF 234u
#define T_BAR_ON 235u
#define T_DOT_ON 236u
#define T_DOT_OFF 237u
#define PAL_PASS 1u
#define PAL_FAIL 2u
#define PAL_WAIT 3u
enum { ROW_ROLE, ROW_TEST, ROW_RATE, ROW_LINK, ROW_CPU, ROW_BURST, ROW_IDLE, ROW_MASK, MENU_ROWS };

char line[32], digits[11];
uint8_t tiles[20], attrs[20], font_base, cursor, shown_running;
void row(uint8_t y, const char *s) {
    uint8_t i;
    for (i = 0; i < 20; ++i) {
        uint8_t c = *s ? *s++ : ' ';
        if (c == '+') tiles[i] = 246;
        else if (c == '/') tiles[i] = 247;
        else if (c == '>') tiles[i] = 248;
        else if (c == '-') tiles[i] = 249;
        else if (c == '.') tiles[i] = 250;
        else if (c == ':') tiles[i] = 251;
        else if (c == '|') tiles[i] = 241;
        else if (c == '}') tiles[i] = T_CURSOR;
        else if (c == '{') tiles[i] = T_LARROW;
        else if (c == '#') tiles[i] = T_CHECK;
        else if (c == '*') tiles[i] = T_CROSS;
        else if (c == '[') tiles[i] = T_BAR_OFF;
        else if (c == ']') tiles[i] = T_BAR_ON;
        else if (c == '(') tiles[i] = T_DOT_ON;
        else if (c == ')') tiles[i] = T_DOT_OFF;
        else tiles[i] = font_min[2u + c] + font_base;
    }
    set_bkg_tiles(0, y, 20, 1, tiles);
    if (running) service();
}
/* CGB attribute bytes pick the palette; the icon and words say the same thing. */
void row_palette(uint8_t y, uint8_t palette) {
    if (_cpu != CGB_TYPE) return;
    memset(attrs, palette, 20);
    VBK_REG = VBK_BANK_1;
    set_bkg_tiles(0, y, 20, 1, attrs);
    VBK_REG = VBK_BANK_0;
}
void clear_screen(void) {
    uint8_t y;
    for (y = 0; y != 18; ++y) { row_palette(y, 0); row(y, ""); }
}

/* A box from row y0 to row y1; its text rows carry '|' at both ends. */
void draw_box(uint8_t y0, uint8_t y1) {
    uint8_t i;
    for (i = 0; i != 20; ++i) tiles[i] = i == 0 ? 242u : (i == 19 ? 243u : 240u);
    set_bkg_tiles(0, y0, 20, 1, tiles);
    for (i = 0; i != 20; ++i) tiles[i] = i == 0 ? 244u : (i == 19 ? 245u : 240u);
    set_bkg_tiles(0, y1, 20, 1, tiles);
}
void draw_arena(void) {
    uint8_t y;
    draw_box(5, 14);
    tiles[0] = 241u;
    for (y = 6; y != 14; ++y) {
        set_bkg_tiles(0, y, 1, 1, tiles); set_bkg_tiles(19, y, 1, 1, tiles);
    }
}

char *number(uint32_t n, uint8_t base) {
    uint8_t i = 10, d;
    digits[10] = 0;
    do { d = n % base; n /= base; digits[--i] = d < 10 ? '0'+d : 'A'+d-10; } while (n);
    return &digits[i];
}
void blank(void) { memset(line, ' ', 20); line[20] = 0; }
void put(uint8_t x, const char *s) {
    while (*s && x < 20) line[x++] = *s++;
}
/* Write a number at column x and return the column after it. */
uint8_t put_n(uint8_t x, uint32_t n, uint8_t base) {
    const char *d = number(n, base);
    put(x, d);
    return x + strlen(d);
}
/* Right-align a number so that it ends just before column end. */
void put_right(uint8_t end, uint32_t n, uint8_t base) {
    const char *d = number(n, base);
    uint8_t len = strlen(d);
    put(end > len ? end - len : 0, d);
}
/* A count past 99999 stops growing on screen; the run has failed long before. */
void put_count(uint8_t end, uint32_t n) { put_right(end, n > 99999ul ? 99999ul : n, 10); }
/* M:SS ending just before column end. */
void put_time(uint8_t end, uint32_t seconds) {
    put_right(end - 3u, seconds / 60u, 10);
    line[end - 3u] = ':';
    line[end - 2u] = '0' + (uint8_t)((seconds % 60u) / 10u);
    line[end - 1u] = '0' + (uint8_t)(seconds % 10u);
}
void count_row(uint8_t y, const char *label, uint32_t n) {
    blank(); put(0, label); put_right(20, n, 10); row(y, line);
}
void pair_row(uint8_t y, const char *a, uint32_t an, const char *b, uint32_t bn) {
    blank(); put(0, a); put_count(10, an); put(11, b); put_count(20, bn); row(y, line);
}

/* The first NO SYNC while no packet has ever arrived is the wait for the other console. */
uint8_t failed(void) { return first_code && !(first_code == 5 && !good); }

/* Rows 0-4 are the same on every page: who, what, how long, verdict. */
void draw_header(void) {
    uint8_t palette;
    blank(); put(0, host ? "HOST  " : "PEER  "); put(6, profiles[profile]); row(0, line);
    blank(); put(0, host ? modes[rate_mode] : "HOST SETS RATE");
    put(16, fast ? "FAST" : "NORM"); row(1, line);
    blank(); put(0, !running ? "STOPPED" : (frozen ? "HELD" : "RUNNING"));
    put(8, double_cpu ? "CPU 2X" : "CPU 1X"); put_time(20, elapsed_seconds); row(2, line);
    blank();
    if (failed()) {
        palette = PAL_FAIL; line[0] = '*'; put(2, "FAIL "); put(7, failures[first_code]);
    } else if (!good) {
        palette = PAL_WAIT; line[0] = '(';
        put(2, host ? "WAITING FOR PEER" : "WAITING FOR HOST");
    } else if (elapsed_seconds >= PASS_SECONDS) {
        palette = PAL_PASS; line[0] = '#'; put(2, "PASS: NO ERRORS");
    } else {
        palette = PAL_WAIT; line[0] = running ? '(' : ')';
        put(2, running ? "NO ERRORS YET" : "STOPPED EARLY");
    }
    row(3, line); row_palette(3, palette);
    blank();
    if (failed()) {
        put(0, "FIRST AT"); put_time(14, first_sec); if (lost) put(15, "DOWN");
    } else if (deadlines) {
        put_count(5, deadlines); put(6, deadlines == 1 ? "LATE UPDATE" : "LATE UPDATES");
    } else if (good && elapsed_seconds < PASS_SECONDS) put(0, "10 MIN FOR A PASS");
    row(4, line);
}

/* Page strip: arrows show that L/R turn the page, dots show which one this is. */
void draw_footer(const char *name) {
    uint8_t i;
    blank(); line[0] = '{'; line[19] = '}'; put(2, name);
    for (i = 0; i != 4; ++i) line[12 + 2u * i] = i == page ? '(' : ')';
    row(16, line);
    row(17, !running ? "START: SETTINGS" : (frozen ? "SELECT: RESUME" : "B STOP  SELECT HOLD"));
}

/* Detail for the first error: expected value, then the value received. */
void draw_detail(uint8_t y) {
    const char *tag;
    uint16_t want, got;
    uint8_t x;
    blank();
    if (!failed()) {
        /* Nothing to explain. */
    } else if (first_code == 4) {
        put(0, "WANT "); put_n(5, first_wanted_seq, 16);
    } else if (first_code == 5) {
        put(0, "NO PACKETS FOR 2 S");
    } else if (first_code >= 9) {
        if (first_code == 9) { tag = "HASH "; want = first_wanted_hash; got = first_got_hash; }
        else if (first_code == 10) {
            tag = first_test_mismatch ? "TEST " : "CMD "; want = first_kind; got = first_got_kind;
        } else { tag = "STEP "; want = first_wanted_epoch; got = first_got_epoch; }
        put(0, tag); x = put_n(strlen(tag), want, 16); line[x] = '>'; put_n(x + 1u, got, 16);
    } else if (first_code == 1) {
        put(0, "CRC "); x = put_n(4, first_expected_crc, 16); line[x] = '>';
        put_n(x + 1u, first_received_crc, 16);
    }
    row(y, line);
}

void draw_link_page(void) {
    uint16_t ov, un;
    uint8_t i, cells;
    CRITICAL { ov = overflow; un = underrun; }
    cells = (uint8_t)((uint32_t)(elapsed_seconds > PASS_SECONDS ? PASS_SECONDS : elapsed_seconds) * 18u / PASS_SECONDS);
    row(5, "");
    blank(); for (i = 0; i != 18; ++i) line[1 + i] = i < cells ? ']' : '['; row(6, line);
    row(7, "");
    count_row(8, "GOOD", good);
    pair_row(9, "CRC", crc_errors, "SEQ", seq_errors);
    pair_row(10, "DATA", data_errors, "GAPS", timeouts);
    pair_row(11, "OV", ov, "UN", un);
    count_row(12, "DROPOUTS", dropouts);
    blank(); put(0, "FIRST "); put(6, failures[failed() ? first_code : 0]); row(13, line);
    blank(); if (failed()) { put(0, "PKT "); put_n(4, first_seq, 16); } row(14, line);
    draw_detail(15);
    draw_footer("LINK");
}

void draw_stress_page(void) {
    stress_state shown = simulation;
    uint8_t i;
    if (!profile) {
        for (i = 5; i != 16; ++i) row(i, "");
        row(6, "NOT USED BY SUSTAIN"); row(8, "PICK A STRESS TEST");
        row(9, "IN THE SETTINGS");
    } else {
        count_row(5, "UPDATES", updates); count_row(6, "SCENES", barriers);
        row(7, "");
        count_row(8, "STATE ERRORS", state_errors);
        count_row(9, "BAD BARRIERS", barrier_errors);
        count_row(10, "SKIPPED STEPS", epoch_errors);
        blank(); put(0, "OLD ACKS"); put_count(17, stale_replies); put(18, "OK"); row(11, line);
        row(12, "");
        blank(); put(0, "STEP"); put_right(16, shown.epoch, 10); row(13, line);
        blank(); put(0, "BALL"); i = put_n(5, shown.x, 10); put_n(i + 1u, shown.y, 10); row(14, line);
        row(15, scene_pending ? "LOADING: HOLD REPLY" : (waiting ? "WAITING FOR ACK" : "UPDATE ACCEPTED"));
    }
    draw_footer("STRESS");
}

void draw_timing_page(void) {
    uint8_t i;
    blank(); put(0, double_cpu ? "CPU DOUBLE SPEED" : "CPU NORMAL SPEED"); row(5, line);
    blank();
    if (!host) put(0, "HOST SETS WIRE RATE");
    else put(0, fast ? (double_cpu ? "WIRE 524288 BIT/S" : "WIRE 262144 BIT/S")
        : (double_cpu ? "WIRE 16384 BIT/S" : "WIRE 8192 BIT/S"));
    row(6, line);
    row(7, "");
    for (i = 8; i != 12; ++i) {
        blank();
        if (i == 8) { put(0, "SLOWEST REPLY"); if (host) put_count(18, max_reply); else put(16, "--"); }
        else if (i == 9) { put(0, "LONGEST GAP"); put_count(18, max_gap); }
        else if (i == 10) { put(0, "RECOVERY"); put_count(18, max_recovery); }
        else { put(0, "LATE UPDATES"); if (host) put_count(19, deadlines); else put(17, "--"); }
        if (i != 11 && (host || i != 8)) put(19, "F");
        row(i, line);
    }
    row(12, "");
    blank();
    if (host) { put(0, "REPLY BUDGET"); put_count(18, reply_budget()); put(19, "F"); }
    else put(0, "HOST SETS BUDGET");
    row(13, line);
    row(14, "F IS ONE FRAME 17 MS");
    row(15, "");
    draw_footer("TIMING");
}

void draw_ball_page(void) {
    blank(); put(0, "STEP"); put_n(5, simulation.epoch, 10); row(15, line);
    draw_footer("BALL");
}

void draw(void) {
    draw_header();
    if (page != 3 || !profile) HIDE_SPRITES;
    if (page == 3) {
        uint8_t y;
        for (y = 5; y != 15; ++y) row(y, "");
        draw_arena();
        if (!profile) {
            blank(); line[0] = line[19] = '|'; put(3, "NOT USED BY SUSTAIN"); row(9, line);
        } else SHOW_SPRITES;
        draw_ball_page();
    } else if (page == 1) draw_stress_page();
    else if (page == 2) draw_timing_page();
    else draw_link_page();
}

void set_cpu_speed(void) {
    uint8_t mask;
    if (_cpu != CGB_TYPE || !!(KEY1_REG & 0x80u) == !!double_cpu) return;
    mask = IE_REG;
    disable_interrupts(); IE_REG = 0; IF_REG = 0; P1_REG = 0x30u;
    /* Preserve the read-only speed bit when requesting the STOP switch. */
    KEY1_REG |= 1u;
    __asm
        .db 0x10, 0x00
    __endasm;
    IE_REG = mask; enable_interrupts();
}

void start_test(void) {
    uint8_t b;
    running = 0; SC_REG = 0;
    good = crc_errors = seq_errors = data_errors = timeouts = dropouts = rejected = 0;
    ff_run = 0;
    elapsed_seconds = second_phase = first_sec = first_seq = first_wanted_seq = 0;
    overflow = underrun = first_expected_crc = first_received_crc = 0;
    wr = rd = active = txpos = done = 0;
    have_seq = window_len = window_pos = first_code = lost = frozen = 0;
    /* A stress test opens on the ball, which shows both consoles still agreeing. */
    page = profile ? 3u : 0u;
    first_kind = first_got_kind = first_test_mismatch = 0;
    first_wanted_epoch = first_got_epoch = first_wanted_hash = first_got_hash = 0;
    waiting = deadline_latched = scene_pending = 0;
    updates = barriers = state_errors = barrier_errors = epoch_errors = deadlines = stale_replies = 0;
    max_reply_sec = max_gap_sec = max_recovery_sec = first_late_sec = near_replies = near_next = 0;
    max_reply = max_gap = max_recovery = busy_checksum = 0; last_load = 0xffffu;
    clock_seen = frame_now(); clock_frames = 0;
    stress_init(&simulation);
    set_cpu_speed();
    begin_update();
    for (b = 0; b != TX_BUFFERS; ++b) {
        make_packet((uint8_t *)tx[b], b);
        ready[b] = 1;
    }
    next_tx = TX_BUFFERS;
    old_time = last_draw = frame_now();
    last_good = frames();
    IF_REG &= (uint8_t)~SIO_IFLAG;
    SB_REG = tx[0][0]; running = 1;
    if (!host) SC_REG = 0x80u | (fast ? 2u : 0u);
}

uint8_t transfer(void) {
    uint16_t started = frame_now();
    done = 0;
    SC_REG = 0x81u | (fast ? 2u : 0u);
    while (!done) {
        service();
        if ((uint16_t)(frame_now() - started) >= 6u) {
            latch(8, expected); ++timeouts; SC_REG = 0; running = 0;
            return 0;
        }
    }
    service();
    /* Allow the external-clock peer ISR to load the next byte. */
    if (rate_mode != 3) delay(double_cpu ? 4u : 2u);
    else if (idle_ticks[idle_step]) {
        /* DIV runs twice as fast at double speed. */
        uint8_t start = DIV_REG, ticks = idle_ticks[idle_step] << (double_cpu ? 1u : 0u);
        while ((uint8_t)(DIV_REG - start) < ticks);
    }
    return 1;
}

const char *menu_label[MENU_ROWS] = {"ROLE", "TEST", "RATE", "LINK", "CPU", "BURST", "IDLE", "MASK"};
const char *role_help[2][2] = {{"START THIS ONE FIRST", "THEN START THE HOST"}, {"START THIS WITHIN", "2 SEC OF THE PEER"}};
const char *test_help[5][2] = {
    {"PACKETS WITH CRC AND", "ORDER CHECKS"}, {"SCENE READY EVERY 32", "PEER STALLS 6 FRAMES"},
    {"3 BUSY FRAMES PER 8", "UPDATES IN TURNS"}, {"BOTH RUN A BALL AND", "COMPARE ITS STATE"},
    {"SCENES + LOAD + BALL", "THE HARDEST TEST"}
};
const char *rate_help[5][2] = {
    {"ONE BYTE THEN WAIT", "FOR THE NEXT FRAME"}, {"FOUR BYTES THEN WAIT", "FOR THE NEXT FRAME"},
    {"NO FRAME WAIT. 2 MS", "GAP BETWEEN BYTES"}, {"BURST AND IDLE BELOW", "SET THE PACING"},
    {"PEER IGNORES RATE", "THE HOST SETS IT"}
};
const char *burst_help[2] = {"BYTES BEFORE A FRAME", "WAIT. ALL: NO WAIT"};
const char *idle_help[2] = {"WAIT AFTER EACH BYTE", "SO THE PEER RE-ARMS"};
const char *mask_help[2] = {"INTERRUPTS OFF FOR", "N LINES EACH FRAME"};
const char *link_help[2][2] = {{"MUST MATCH ON BOTH", "8192 BIT/S AT 1X"}, {"MUST MATCH ON BOTH", "262144 BIT/S AT 1X"}};
const char *cpu_help[2][2] = {{"CPU SPEED CAN DIFFER", "HOST CPU SETS WIRE"}, {"2X CPU DOUBLES THE", "HOST WIRE CLOCK"}};

/* Changing Burst or Idle under a preset starts Custom from that preset. */
void make_custom(void) {
    if (rate_mode == 3) return;
    burst_len = burst(); idle_step = 6; rate_mode = 3;
}
/* A number and a unit, for the rows whose values are counts. */
char value_text[12];
const char *with_unit(uint16_t n, const char *unit) {
    strcpy(value_text, number(n, 10)); strcat(value_text, unit);
    return value_text;
}
const char *burst_text(uint8_t n) { return !n ? "ALL" : with_unit(n, n == 1 ? " BYTE" : " BYTES"); }
const char *idle_text(uint8_t rate, uint8_t step) {
    if (rate != 3) return "2 MS";
    return idle_us[step] >= 1000u ? with_unit(idle_us[step] / 1000u, " MS") : with_unit(idle_us[step], " US");
}
const char *masked_text(uint8_t step) {
    return !step ? "OFF" : with_unit(masked_lines[step], step == 1 ? " LINE" : " LINES");
}
const char *menu_value(uint8_t r) {
    switch (r) {
    case ROW_ROLE: return host ? "HOST" : "PEER";
    case ROW_TEST: return profiles[profile];
    case ROW_RATE: return host ? modes[rate_mode] : "SET BY HOST";
    case ROW_LINK: return fast ? "CGB FAST" : "NORMAL";
    case ROW_CPU: return double_cpu ? "DOUBLE" : "NORMAL";
    case ROW_BURST: return host ? burst_text(burst()) : "SET BY HOST";
    case ROW_IDLE: return host ? idle_text(rate_mode, idle_step) : "SET BY HOST";
    default: return masked_text(masked_step);
    }
}
void menu_help(const char **two) { row(13, two[0]); row(14, two[1]); }
void draw_menu_row(uint8_t r) {
    const char *value = menu_value(r);
    uint8_t length = strlen(value);
    blank(); line[0] = line[19] = '|';
    put(2, menu_label[r]); put(7, value);
    if (cursor == r) {
        line[1] = '}';
        /* Arrows mark the value that Left/Right changes. */
        if (length < 12) { line[6] = '{'; line[7 + length] = '}'; }
    }
    row(3 + r, line);
}
void change_setting(int8_t step) {
    switch (cursor) {
    case ROW_ROLE: host ^= 1u; break;
    case ROW_TEST: profile = (profile + 5u + step) % 5u; break;
    case ROW_RATE: rate_mode = (rate_mode + 4u + step) % 4u; break;
    case ROW_LINK: fast ^= 1u; break;
    case ROW_CPU: if (_cpu == CGB_TYPE) double_cpu ^= 1u; break;
    case ROW_BURST: if (host) { make_custom(); burst_len = (burst_len + 17u + step) % 17u; } break;
    case ROW_IDLE: if (host) { make_custom(); idle_step = (idle_step + 8u + step) % 8u; } break;
    default: masked_step = (masked_step + 8u + step) % 8u;
    }
}

void menu(void) {
    uint8_t previous = 0, keys, pressed, r, dirty = 1, blink = 2, phase;
    HIDE_SPRITES;
    clear_screen();
    row(0, "LINK SUSTAIN v1.2");
    draw_box(2, 11);
    while (joypad() & J_START) vsync();
    for (;;) {
        if (dirty) {
            dirty = 0;
            for (r = 0; r != MENU_ROWS; ++r) draw_menu_row(r);
            switch (cursor) {
            case ROW_ROLE: menu_help(role_help[host ? 1 : 0]); break;
            case ROW_TEST: menu_help(test_help[profile]); break;
            case ROW_RATE: menu_help(rate_help[host ? rate_mode : 4]); break;
            case ROW_LINK: menu_help(link_help[fast ? 1 : 0]); break;
            case ROW_CPU: menu_help(cpu_help[double_cpu ? 1 : 0]); break;
            case ROW_BURST: menu_help(burst_help); break;
            case ROW_IDLE: menu_help(idle_help); break;
            default: menu_help(mask_help);
            }
        }
        phase = (frame_now() >> 5) & 1u;
        if (phase != blink) { blink = phase; row(16, phase ? "    PRESS START" : ""); }
        vsync(); keys = joypad(); pressed = keys & ~previous; previous = keys;
        if (pressed & J_UP) { cursor = (cursor + MENU_ROWS - 1u) % MENU_ROWS; dirty = 1; }
        if (pressed & J_DOWN) { cursor = (cursor + 1u) % MENU_ROWS; dirty = 1; }
        if (pressed & J_LEFT) { change_setting(-1); dirty = 1; }
        if (pressed & J_RIGHT) { change_setting(1); dirty = 1; }
        if (pressed & J_START) break;
    }
    clear_screen(); start_test();
}

void main(void) {
    uint8_t keys, pressed, previous = 0, i;
    font_t handle;
    const palette_color_t colors[4] = {RGB(31,31,27), RGB(21,24,19), RGB(10,14,10), RGB(1,3,2)};
    const palette_color_t pass[4] = {RGB(31,31,27), RGB(21,24,19), RGB(6,16,8), RGB(1,9,3)};
    const palette_color_t fail[4] = {RGB(31,31,27), RGB(26,20,18), RGB(24,6,5), RGB(20,1,1)};
    const palette_color_t wait[4] = {RGB(31,31,27), RGB(26,24,16), RGB(16,12,2), RGB(12,7,0)};
    font_init(); handle = font_load(font_min);
    font_base = ((pmfont_handle)handle)->first_tile;
    if (_cpu == CGB_TYPE) {
        set_bkg_palette(0, 1, colors); set_sprite_palette(0, 1, colors);
        set_bkg_palette(PAL_PASS, 1, pass); set_bkg_palette(PAL_FAIL, 1, fail);
        set_bkg_palette(PAL_WAIT, 1, wait);
    }
    set_bkg_data(T_CURSOR, 8, ui_tiles);
    set_bkg_data(240, 6, frame_tiles);
    set_bkg_data(246, 6, punctuation_tiles);
    set_sprite_data(0, 1, ball_tiles); set_sprite_tile(0, 0);
    SHOW_BKG; DISPLAY_ON;
    add_SIO(serial_isr);
    /* Its default end waits for a safe LCD mode, so a byte that lands inside a
       tile write cannot make the write miss. */
    set_interrupts(VBL_IFLAG | SIO_IFLAG);
    menu(); shown_running = running; draw();
    for (;;) {
        if (running) {
            workload(); masked_workload(); begin_update();
            if (host) {
                uint8_t n = burst();
                for (i = 0; i != (n ? n : 4u) && running; ++i)
                    if (!transfer()) break;
                if (n) vsync();
            } else vsync();
            service();
        } else vsync();
        if (page == 3 && profile && !frozen) {
            move_sprite(0, 16u + ((uint16_t)(simulation.x - 8u) * 136u) / 143u,
                64u + ((uint16_t)(simulation.y - 16u) * 56u) / 111u);
        }
        keys = joypad(); pressed = keys & ~previous; previous = keys;
        if (pressed & (J_LEFT | J_RIGHT)) {
            page = (page + ((pressed & J_RIGHT) ? 1u : 3u)) % 4u; draw();
        }
        if (running && (pressed & J_SELECT)) { frozen ^= 1u; draw(); }
        if (pressed & J_B) { running = 0; SC_REG = 0; frozen = 0; }
        /* A stop from B or from a serial hang both end up here. */
        if (shown_running && !running) { shown_running = 0; draw(); }
        if (!running && (pressed & J_START)) { menu(); previous = J_START; shown_running = running; draw(); }
        if (running && !frozen && (uint16_t)(frame_now() - last_draw) >= 30u) {
            last_draw = frame_now(); draw();
        }
    }
}
