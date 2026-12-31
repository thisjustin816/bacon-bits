GBDK_HOME ?= /opt/gbdk/
PYTHON ?= python3
VARIANT ?= mbc5
BUILD_DIR ?= build
export BB_BUILD_DIR = $(BUILD_DIR)
CC = $(GBDK_HOME)/bin/lcc
# ROM banks: 8, or more for a large release, which fills the rest with test data.
BANKS ?= 8
FLAGS = -I$(BUILD_DIR) -Isrc -Ivendor/link-sustain -DBB_ROM_BANKS=$(BANKS) -Wm-yc -Wm-ys -Wm-yo$(BANKS) -Wm-ynBACONBENCH -Wl-m -Wl-j -Wi-e
ifeq ($(VARIANT),mbc3)
FLAGS += -DBB_MBC3 -Wm-yt0x10 -Wm-ya4
else ifeq ($(VARIANT),mbc5-sram128)
FLAGS += -DBB_SRAM128 -Wm-yt0x1b -Wm-ya16
else
FLAGS += -Wm-yt0x1e -Wm-ya4 -Wm-yp0x149=0x05
endif
ifneq ($(AUTORUN),)
FLAGS += -DBB_AUTORUN=$(AUTORUN)
endif
ifneq ($(BANKS),8)
LARGE = src/large.c
endif
SOURCES = $(BUILD_DIR)/adapted/rumble.c src/main.c src/common.c src/scenes.c src/rumble_ui.c src/manifest.c src/hardware_art.c src/rtc.c src/led.c src/ir.c src/printer.c src/audio.c src/tones.c src/buttons.c src/focus.c src/display.c src/flicker.c src/sram.c src/burn.c src/slowdown.c src/slowdown_asm.s src/report.c $(LARGE) src/platform_details.c $(BUILD_DIR)/adapted/platform.c $(BUILD_DIR)/adapted/link.c $(BUILD_DIR)/adapted/protocol.c $(BUILD_DIR)/adapted/stress.c
all:
	mkdir -p $(BUILD_DIR)
	$(PYTHON) tools/art.py
	$(PYTHON) tools/scenes.py
	$(PYTHON) tools/logo.py
	$(PYTHON) tools/flicker_art.py
	$(PYTHON) tools/controls_art.py
	$(PYTHON) tools/hardware_art.py
	$(PYTHON) tools/tones.py
	$(PYTHON) tools/adapt.py
	$(PYTHON) tools/compile.py --cc $(CC) --output $(BUILD_DIR) -- $(FLAGS) $(SOURCES)
	$(PYTHON) tools/adapt.py
	$(PYTHON) tools/compile.py --cc $(CC) --output $(BUILD_DIR) -- $(FLAGS) $(SOURCES)
	$(PYTHON) tools/manifest.py
	$(PYTHON) tools/compile.py --cc $(CC) --output $(BUILD_DIR) -- $(FLAGS) $(SOURCES)
ifneq ($(BANKS),8)
	$(PYTHON) tools/large.py
endif
	$(PYTHON) tools/check_build.py

mbc3:
	$(MAKE) VARIANT=mbc3 BUILD_DIR=build/mbc3 all

mbc5-sram128:
	$(MAKE) VARIANT=mbc5-sram128 BUILD_DIR=build/mbc5-sram128 all

mbc3-2m:
	$(MAKE) VARIANT=mbc3 BANKS=128 BUILD_DIR=build/mbc3-2m all

mbc5-8m:
	$(MAKE) VARIANT=mbc5 BANKS=512 BUILD_DIR=build/mbc5-8m all

releases: all mbc3 mbc5-sram128 mbc3-2m mbc5-8m
	$(PYTHON) tools/releases.py

release: releases

clean:
	rm -rf build
.PHONY: all release releases mbc3 mbc5-sram128 mbc3-2m mbc5-8m clean
