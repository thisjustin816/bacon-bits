"""The browser's cards in order for each release: its art, focus borders and suites follow this list."""
_START=['Platform','Report','Link']
_MIDDLE=['Audio','Buttons','Display','SRAM','Burn in']
_END=['Infrared','Flicker','Printer','Slowdown']
# An MBC3 cartridge has no light to drive, and the 128 KiB release has no motor or clock.
_MBC5=_START+['Rumble']+_MIDDLE+['Cart LED']+_END
_MBC3=_START+['Clock']+_MIDDLE+_END
CARDS={'mbc3_large':_MBC3+['Big ROM'],'mbc3':_MBC3,'sram128':_START+_MIDDLE+['Cart LED']+_END,'mbc5_large':_MBC5+['Big ROM'],'mbc5':_MBC5}
GUARDS={'mbc3_large':'#if defined(BB_MBC3) && defined(BB_LARGE)','mbc3':'#elif defined(BB_MBC3)','sram128':'#elif defined(BB_SRAM128)','mbc5_large':'#elif defined(BB_LARGE)','mbc5':'#else'}
