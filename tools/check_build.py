"""Reject a moved assembly entry, stale return gate, or an overflowing ROM bank."""
from pathlib import Path
# Static WRAM ends below this; tests/stack_depth.py measures the stack above it.
STACK_FLOOR=0xdc00
import os
import re,json
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/os.environ.get('BB_BUILD_DIR','build')
syms={n:int(v,16) for n,v in re.findall(r'^DEF (\S+) (0x[\da-fA-F]+)$',(BUILD/'bacon-bits.noi').read_text(),re.M)}
assert syms['_serial_isr']<0x4000,'The serial interrupt must stay callable while the UI switches banks'
assert syms['_rumble_program']==0x34000,hex(syms['_rumble_program'])
rom=(BUILD/'bacon-bits.gbc').read_bytes();banks=len(rom)//0x4000;assert len(rom)==banks*0x4000 and banks in (8,128,512) and rom[0x148]=={8:2,128:6,512:8}[banks],(len(rom),rom[0x148])
assert rom[0x143]==0x80 and (rom[0x147],rom[0x149]) in [(0x1e,5),(0x10,3),(0x1b,4)]
header=0
for byte in rom[0x134:0x14d]:header=(header-byte-1)&255
assert header==rom[0x14d]
assert (banks==8)==('_large_run' not in syms),'Big ROM belongs to the large releases alone'
assert (sum(rom[:0x14e])+sum(rom[0x150:]))&65535==int.from_bytes(rom[0x14e:0x150],'big')
labels=json.loads((BUILD/'rumble-labels.json').read_text())
# A return-gate call occurs directly after the four-button comparison.
body=rom[3*0x4000:4*0x4000]
gate=syms['_rumble_gate'];needle=b'\xcd'+gate.to_bytes(2,'little')
assert needle in body,'The assembly return hook points at an earlier link'
draw=labels['draw_all']-0x4000
assert body[draw:draw+3]==b'\xcd'+syms['_rumble_draw_gate'].to_bytes(2,'little'),'The graphical rumble bridge is stale'
areas=re.findall(r'^(_CODE(?:_\d+)?|_HOME)\s+([\dA-F]+)\s+([\dA-F]+)',(BUILD/'bacon-bits.map').read_text(),re.M)
for name,start,size in areas:
 start=int(start,16);size=int(size,16)
 assert (start&0xffff)+size <= (0x4000 if start<0x4000 else 0x8000),(name,start,size)
 print(f'{name}: {size} bytes, ends {start+size:05x}')
# Slowdown's timed code runs while any bank is mapped and its cycle counts
# leave out bank switching, so it must sit in bank 0.
for name in ('_slow_burn','_slow_vbl','_slow_update','_slow_joy'):assert syms[name]<0x4000,(name,hex(syms[name]))
assert rom[0x60:0x63]==bytes([0xc3])+syms['_slow_joy'].to_bytes(2,'little'),('The joypad vector does not reach its handler',rom[0x60:0x63].hex())
assert syms['_slowdown_run']>>16==1,'Slowdown moved out of its allocated code bank'
# Burn In's scratch test writes all of the shared buffer and Slowdown's run
# state must stay inside it.
shared=syms['_bb_shared']
assert syms['_slow_sched']+120<=shared+256,'Slowdown run state outgrew the shared buffer'
print('Mapper header, '+str(banks*16)+' KiB image, bank bounds, fixed serial interrupt and assembly return gate passed')

assert syms['_burn_expected']==0x74000,hex(syms['_burn_expected'])
import binascii
for bank in range(8):
 data=rom[bank*16384:(bank+1)*16384]
 if bank==0:data=data[:0x14e]+data[0x150:]
 if bank==7:data=data[16:]
 assert binascii.crc_hqx(data,0xffff)==int.from_bytes(rom[7*16384+bank*2:7*16384+bank*2+2],'little'),bank
# Cart report tells one bank from another by this sample, so no two may match.
samples=[rom[bank*16384+0x800:bank*16384+0x1000:64] for bank in range(8)]
assert len(set(samples))==8 and all(len(set(sample))>8 for sample in samples),'Cart report cannot tell the ROM banks apart'
if banks>8:
 from large import EDGES
 for bank in range(8,banks):
  data=rom[bank*0x4000:(bank+1)*0x4000];tag=bank.to_bytes(2,'little')+(bank^0xffff).to_bytes(2,'little')
  assert all(data[at:at+4]==tag for at in EDGES) and binascii.crc_hqx(data,0xffff)==0,('Test data',bank)
 print(f'Banks 8 to {banks-1} carry their numbers and checksums')
print(str({3:32,5:64,4:128}[rom[0x149]])+' KiB SRAM header and independent per-bank CRC manifest passed')

for name,start,size in re.findall(r'^(_DATA|_INITIALIZED)\s+([\dA-F]+)\s+([\dA-F]+)',(BUILD/'bacon-bits.map').read_text(),re.M):
 start=int(start,16);size=int(size,16)
 assert start+size<=STACK_FLOOR,(name,start,size)
 print(f'{name}: {size} bytes, ends {start+size:04x}; stack reserve remains')

# Verify the compiled font and every scene's tile range against the shared layout.
from lettering import tiles as font_tiles
font=syms['_bb_font'];assert rom[font:font+1536]==font_tiles(), 'The compiled mixed-case font is stale'
scene_source=(ROOT/'src/scene_data.h').read_text()
# Each release has its own table; hold every one of them to the budget.
per_release=[[int(row.split(',')[0]) for row in re.findall(r'\{([^{}]+)\}',table)] for table in re.findall(r'scene_sizes\[8\]\[5\]=\{(.+)\};',scene_source)]
assert len(per_release)==5 and all(len(table)==8 for table in per_release),per_release
counts=[max(column) for column in zip(*per_release)]
# The tile layout comes from src/bb.h and the code that loads each range, so a
# moved base or a longer range is judged by its real values.
ui={n:int(v,0) for n,v in re.findall(r'^#define (UI_\w+) (\d+|0x[\da-fA-F]+)u?$',(ROOT/'src/bb.h').read_text(),re.M)}
main_source=(ROOT/'src/main.c').read_text();art=(ROOT/'src/art.h').read_text()
def art_tiles(name):return len(re.findall(r'0x[\da-fA-F]{2}',re.search(name+r'\[\] = \{([^}]+)\}',art)[1]))//16
chrome=int(re.search(r'set_bkg_data\(UI_CHROME,(\d+),bb_chrome\)',main_source)[1]);probes=int(re.search(r'set_bkg_data\(UI_PASS,(\d+),bb_probes\)',main_source)[1])
assert art_tiles('bb_font')==ui['UI_FONT_COUNT'] and art_tiles('bb_chrome')==chrome and art_tiles('bb_probes')==probes,(art_tiles('bb_font'),art_tiles('bb_chrome'),art_tiles('bb_probes'))
assert ui['UI_FONT_COUNT']<=ui['UI_CHROME'] and ui['UI_CHROME']+chrome<=ui['UI_PASS'],'Chrome overlaps the font or the probe marks'
assert ui['UI_PASS']+probes<=ui['UI_LINK_BALL']<ui['UI_LINK_RING']<ui['UI_ART'],'Link sprites overlap the font or instruments'
assert max(counts)<=128,counts
assert ui['UI_ART']+max(counts)<=ui['UI_FOCUS'],'Instrument tiles overlap the focus border'
focus_slots=eval(re.search(r'^ slots=(.+)$',(ROOT/'tools/controls_art.py').read_text(),re.M)[1],{'range':range,'list':list})
assert focus_slots==list(range(ui['UI_FOCUS'],ui['UI_FOCUS']+8))+list(range(ui['UI_FOCUS_EXTRA'],ui['UI_FOCUS_EXTRA']+4)),('Focus art slots differ from src/bb.h',focus_slots)
assert max(focus_slots)<256,'Focus border runs past the tile table'
label_slots=set(map(int,re.search(r'slots\[\]=\{([^}]+)\}',main_source)[1].split(',')))
assert label_slots.isdisjoint(focus_slots), 'Focus patterns overlap centered-label slots'
assert max(label_slots)<ui['UI_FONT_COUNT'],'Centered-label slots run past the font'
# The version on the menu is drawn from the same font, so none of its characters may be borrowed.
version=(ROOT/'VERSION').read_text().strip()
assert re.fullmatch(r'\d+\.\d+\.\d+\+?',version) and len(version)<=6 and label_slots.isdisjoint(ord(c)-32 for c in 'v'+version+' of'),('Version text uses a centered-label slot',version)
# An odd label of n letters borrows n+1 slots on its page.
from cards import CARDS
for release,names in CARDS.items():
 for page in range(0,len(names),4):
  need=sum(len(name)+1 for name in names[page:page+4] if len(name)&1)
  assert need<=len(label_slots),('Centered labels need too many slots',release,names[page:page+4],need)
controls=(ROOT/'src/button_data.h').read_text()
button_bytes=re.search(r'button_tiles\[\]=\{([^}]+)\}',controls)[1].split(',')
assert len(button_bytes)==37*16, 'Live D-pad tile budget changed'
faces=len(re.search(r'face_tiles\[\]=\{([^}]+)\}',controls)[1].split(','))//16
assert ui['UI_ART']+37<=ui['UI_FACES'] and ui['UI_FACES']+faces<=ui['UI_FOCUS'],('Button faces overlap the D-pad or the focus border',faces)
assert ui['UI_ART']+counts[1]<=ui['UI_STEMS'] and ui['UI_STEMS']+art_tiles('bb_stems')<=ui['UI_FOCUS'],('Port marks overlap the Platform scene or the focus border',counts[1])
print(f'Mixed-case font and instrument ranges passed; browser uses {ui["UI_PASS"]+probes+max(counts)+8} resident tiles, including focus; live D-pad uses 37 tiles')

# Flicker keeps the UI font resident while both maps alternate.
flicker=(ROOT/'src/flicker_data.h').read_text()
flicker_source=(ROOT/'src/flicker.c').read_text()
sizes={}
for name in ('preview','reference'):
 values=re.search(r'flicker_'+name+r'_tiles\[\]=\{([^}]+)\}',flicker)[1].split(',')
 assert len(values)%16==0,(name,len(values));sizes[name]=len(values)//16
preview=int(re.search(r'set_bkg_data\((\d+),sizeof\(flicker_preview_tiles\)',flicker_source)[1])
phases=int(re.search(r'set_bkg_data\((\d+)u\+phase\*count\+t',flicker_source)[1])
reference=int(re.search(r'set_bkg_data\((\d+),sizeof\(flicker_reference_tiles\)',flicker_source)[1])
actor,actors=map(int,re.search(r'set_sprite_data\((\d+),(\d+),flicker_actor\)',flicker_source).groups())
# The full view streams two phases of n*n tiles; a checker cell of c pixels
# repeats every n tiles once its factors of two are removed, as in prepare().
cell=lambda c:c if c&1 else c>>1 if (c>>1)&1 else c>>2
full=2*max(cell(c)**2 for c in range(1,9))
assert preview==phases==ui['UI_ART'],(preview,phases,'Flicker tiles must start after the resident UI tiles')
assert preview+max(sizes['preview'],full)<=reference,('Flicker preview or full-view tiles overlap the reference',sizes['preview'],full,reference)
assert reference+sizes['reference']<=actor and actor+actors<=ui['UI_FOCUS'],('Flicker reference, sprites and focus overlap',reference,sizes['reference'],actor,actors)
assert syms['_flicker_run']>>16==4,'Flicker moved out of its allocated code bank'
print(f'Flicker fits {ui["UI_PASS"]+probes+full+sizes["reference"]+actors} resident patterns, {actors} sprites, and both preloaded LCD maps')

# The Color header's tiles live alone in VRAM bank 1 and its map covers rows 0-2.
logo=(ROOT/'src/logo.h').read_text()
logo_tiles=int(re.search(r'BB_LOGO_TILES (\d+)',logo)[1])
logo_map=re.search(r'bb_logo_map\[\]=\{([^}]+)\}',logo)[1].split(',')
assert logo_tiles<=256 and len(logo_map)==60 and max(map(int,logo_map))<logo_tiles,(logo_tiles,len(logo_map))
print(f'Color header uses {logo_tiles} tiles in VRAM bank 1')

# Settings rows print a label at column 2 and a value from column 11 to 18,
# so a ninth label letter touches the value and a ninth value letter is cut.
def call_arguments(source,name):
 for match in re.finditer(r'\b'+name+r'\(',source):
  depth,at,args,start,quote=1,match.end(),[],match.end(),None
  while depth:
   c=source[at]
   if quote:
    if c=='\\':at+=1
    elif c==quote:quote=None
   elif c in '"\'':quote=c
   elif c=='(':depth+=1
   elif c==')':depth-=1
   elif c==',' and depth==1:args.append(source[start:at]);start=at+1
   at+=1
  args.append(source[start:at-1]);yield args
# Text can also come from a string table indexed in the call, such as a list of
# button names, so the entries of every table named there are checked too.
def tables(source):
 return {name:body for name,body in re.findall(r'\b(\w+)\s*\[[^\]]*\]\s*=\s*\{([^{}]*)\}',source)}
too_long=[];checked=0
for path in sorted(ROOT.glob('src/*.c'))+sorted(ROOT.glob('src/*.inc'))+[BUILD/'adapted/link.c']:
 source=path.read_text()
 # A table may sit in an included file.
 known=tables(source)
 for include in re.findall(r'#include "(\w+\.inc)"',source):known.update(tables((ROOT/'src'/include).read_text()))
 for name,columns in [('ui_field',(1,2)),('ui_value',(1,))]:
  for args in call_arguments(source,name):
   for column in columns:
    texts=re.findall(r'"((?:[^"\\]|\\.)*)"',args[column])
    for table in re.findall(r'\b(\w+)\s*\[',args[column]):texts+=re.findall(r'"((?:[^"\\]|\\.)*)"',known.get(table,''))
    checked+=len(texts);too_long+=[(path.name,text) for text in texts if len(text)>8]
assert not too_long,('Settings text wider than its eight columns',too_long)
print(f'Every settings label and value fits its eight columns ({checked} strings, including indexed tables)')
wide=[];asked=0
for path in sorted(ROOT.glob('src/*.c'))+sorted(ROOT.glob('src/*.inc')):
 for args in call_arguments(path.read_text(),'ui_confirm'):
  texts=re.findall(r'"((?:[^"\\]|\\.)*)"',','.join(args))
  asked+=len(texts);wide+=[(path.name,text) for text in texts if len(text)>17]
assert asked and not wide,('Question wider than the 17 columns from its left edge',wide)
print(f'Every question fits the 17 columns from its left edge ({asked} strings)')
