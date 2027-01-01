"""Capture cartridge inputs and animations from the compiled release ROMs."""
from pathlib import Path
import random,tempfile,shutil
from PIL import Image,ImageDraw
from cart import place
from pyboy import PyBoy
from media import record
LABELS={'Platform':'Platform','Link':'Link','Rumble':'Rumble','Audio':'Audio','Buttons':'D-pad diagonals','Display':'Display settings','SRAM':'SRAM pattern check','Burn in':'Burn in','Cart LED':'Cart LED','Infrared':'Infrared','Flicker':'Flicker comparison','Printer':'Printer','Clock':'Clock','Slowdown':'Slowdown Pulse run','Report':'Cart report'}
ROOT=Path(__file__).resolve().parents[1];shots=[];browsers=[]
with tempfile.TemporaryDirectory() as td:
 # The Clock comes from the MBC3 release; the Printer prints on PyBoy's printer.
 for name in LABELS:
  variant='mbc3' if name=='Clock' else '';pick=place(variant or 'mbc5',name)
  f=Path(td)/f'{name}.gbc';shutil.copy(ROOT/'build'/variant/'bacon-bits.gbc',f)
  paper=dict(printer=True,printer_output=td) if name=='Printer' else {}
  p=PyBoy(str(f),window='null',sound_emulated=False,**paper);p.set_emulation_speed(0)
  def press(k,after=30):p.button_press(k);p.tick(8,True);p.button_release(k);p.tick(after,True)
  try:
   p.tick(240,True)
   for _ in range(pick):press('right')
   if not variant and pick%4==0:browsers.append(p.screen.image.convert('RGB'))
   if name=='Platform':
    frames=[]
    for _ in range(40):p.tick(2,True);frames.append(p.screen.image.convert('RGB').resize((480,432),Image.Resampling.NEAREST))
    frames[0].save(ROOT/'assets/browser.gif',save_all=True,append_images=frames[1:],duration=34,loop=0)
   press('a');p.tick(90,True)
   if name=='Report':
    # Save memory in use, so the banks can be told apart.
    rng=random.Random(1)
    for bank in range(8):p.memory[bank,0xa000:0xc000]=[rng.randrange(256) for _ in range(8192)]
    p.tick(500,True);press('a');press('down');press('a');p.tick(400,True);press('select')
   elif name not in ('Platform','Rumble'):
    if name=='Buttons':
     for _ in range(3):press('down')
    if name=='SRAM':press('down')
    # Slowdown runs its Pulse preset.
    if name=='Slowdown':press('down');press('down')
    press('a');p.tick(60,True)
   if name=='Link':press('start')
   if name=='Audio':press('a')
   if name=='Buttons':p.button_press('up');p.button_press('right');p.tick(16,True)
   if name=='SRAM':press('a');press('down');press('a',after=40)
   if name in ('Burn in','Cart LED','Infrared','Printer','Slowdown','Clock'):press('a')
   p.tick({'Printer':300,'Clock':90,'Slowdown':150}.get(name,0),True)
   if name=='Audio':
    frames=[]
    for _ in range(40):p.tick(2,True);frames.append(p.screen.image.convert('RGB').resize((480,432),Image.Resampling.NEAREST))
    frames[0].save(ROOT/'assets/audio.gif',save_all=True,append_images=frames[1:],duration=34,loop=0)
   p.screen.image.save(ROOT/'build'/f'review-test-{name}.png');shots.append(p.screen.image.convert('RGB'))
  finally:p.stop(save=False)
 board=Image.new('RGB',(680,848),(227,219,200));d=ImageDraw.Draw(board)
 for i,(im,label) in enumerate(zip(shots,LABELS.values())):
  x=8+i%4*168;y=8+i//4*168;board.paste(im,(x,y));d.text((x,y+146),label,fill=(64,40,32))
 # The last row holds the four browser pages.
 for i,im in enumerate(browsers):board.paste(im,(8+i*168,680))
 board.resize((1360,1696),Image.Resampling.NEAREST).save(ROOT/'assets/review.png')
 # Presets remain part of the shared UI.
 preset_shots=[]
 for name in ('Link','Audio','Buttons','Display','SRAM','Burn in','Slowdown'):
  f=Path(td)/f'preset-{name}.gbc';shutil.copy(ROOT/'build/bacon-bits.gbc',f);p=PyBoy(str(f),window='null',sound_emulated=False);p.set_emulation_speed(0);p.tick(240,True)
  try:
   for _ in range(place('mbc5',name)):press('right')
   press('a');p.tick(60,True);preset_shots.append(p.screen.image.convert('RGB'))
  finally:p.stop(save=False)
 board=Image.new('RGB',(1184,160),(227,219,200))
 for i,im in enumerate(preset_shots):board.paste(im,(8+i*168,8))
 board.resize((2368,320),Image.Resampling.NEAREST).save(ROOT/'assets/presets.png')
 # Native menu focus and live controls, in both display modes.
 controls=[]
 for cgb in [True,False]:
  f=Path(td)/f'controls-{cgb}.gbc';shutil.copy(ROOT/'build/bacon-bits.gbc',f)
  p=PyBoy(str(f),window='null',sound_emulated=False,cgb=cgb);p.set_emulation_speed(0)
  try:
   p.tick(240,True)
   for _ in range(place('mbc5','Buttons')):press('right')
   controls.append(p.screen.image.convert('RGB'))
   press('a');press('a');p.button_press('up');p.button_press('right');p.tick(24,True)
   controls.append(p.screen.image.convert('RGB'))
  finally:p.stop(save=False)
 board=Image.new('RGB',(336,328),(227,219,200));d=ImageDraw.Draw(board)
 for i,im in enumerate(controls):
  x=4+i%2*168;y=4+i//2*164;board.paste(im,(x,y));d.text((x,y+146),('Color' if i<2 else 'Monochrome')+(' menu' if i%2==0 else ' live buttons'),fill=(64,40,32))
 board.resize((1008,984),Image.Resampling.NEAREST).save(ROOT/'assets/controls.png')
record(['audio.gif','browser.gif','controls.png','presets.png','review.png'],{'mbc5':'build/bacon-bits.gbc','mbc3':'build/mbc3/bacon-bits.gbc'},'PyBoy')
