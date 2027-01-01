"""What a person reads: warnings before a save is changed, results that say what they
prove, settings kept between visits, and what each release and console is offered."""
from pathlib import Path
import argparse,concurrent.futures,shutil
from pyboy import PyBoy
from cart import ORDER,ROMS,ROOT,Cart,base
from header import pyboy_header

def seen(c,*words):
 for word in words:assert word in c.text(),(word,c.text())
def unseen(c,*words):
 for word in words:assert word not in c.text(),(word,c.text())
def until(c,words,limit=4000):
 for _ in range(limit//4):
  if words in c.text():return c.tick(8)
  c.tick(4)
 raise AssertionError((words,'never shown',c.text()))
VERSION=(ROOT/'VERSION').read_text().strip()
def status(c):
 """The words in the bottom border, which a result ends with the version."""
 return c.row(15).strip('# ').removesuffix(VERSION).strip('# ')
def sram_run(c,preset,banks=1):
 """A preset of SRAM on fewer banks, past its question."""
 c.go('SRAM');c.preset(preset);c.press('down')
 while c.get('ram_banks')>banks:c.press('left')
 c.press('a')
 if preset>1:c.press('down');c.press('a',after=12)
def again(c):
 """The same cartridge after power off: the save stays and everything else is new."""
 folder=Path(c.folder.name);c.p.stop(save=True);path=folder/'cart.gbc'
 c.p=PyBoy(str(path),window='null',sound_emulated=False);c.p.set_emulation_speed(0);c.tick(240)

def warnings(variant):
 """Each way to lose a save says so in the list, on its settings page and in the question."""
 c=Cart(ROMS[variant])
 c.go('SRAM');c.press('a');assert c.row(17).strip()=='Read saved record',c.row(17)
 for note in ('Erases save, banks','Erases save, bits','Erases save, 1 h+'):c.press('down');assert c.row(17).strip()==note,(note,c.row(17))
 c.press('b')
 for preset in (2,3,4):
  c.go('SRAM');c.preset(preset);assert status(c)=='Erases your save',status(c)
  c.press('a');seen(c,'Erase save RAM?','Your save is lost');c.press('b');c.press('b')
 c.go('SRAM');c.preset(1);assert 'Erases' not in c.text() and 'Read only' in c.text(),c.text();c.press('b')
 if 'Clock' in c.order:
  for preset,question in ((3,'Halt clock test?'),(4,'Change RTC time?')):
   c.go('Clock');c.preset(preset);c.press('a');seen(c,question,'Overwrites 16','bytes of save RAM')
   # The question and its two lines start in one column, each with an empty row below it.
   assert [c.row(y)[1:3]!='  ' and c.row(y)[1]==' ' for y in range(5,12)]==[False,True,False,True,False,True,False],c.text();c.press('b');c.press('b')
 c.close()

def mode_and_note(variant):
 """No frame of SRAM's settings shows one mode with the warning of another."""
 for cgb in (True,False):
  c=Cart(ROMS[variant],cgb);c.go('SRAM');c.preset(1);seen_modes=set()
  for key in ('right','right','right','left','left'):
   c.p.button_press(key)
   for frame in range(24):
    c.tick()
    if frame==8:c.p.button_release(key)
    mode=c.row(6)[11:19].strip();seen_modes.add(mode);assert (mode=='Verify')==(status(c)=='Read only') and (mode!='Verify')==(status(c)=='Erases your save'),(cgb,key,frame,mode,status(c))
  assert seen_modes=={'Verify','Write','Cycle'},seen_modes;c.close()

def version_on_results(variant):
 """A photo of a result names the version that gave it."""
 for cgb in (True,False):
  c=Cart(ROMS[variant],cgb);ends=lambda y:c.row(y).rstrip(' #').endswith(VERSION)
  sram_run(c,1);until(c,'SRAM result');assert ends(17),c.text();c.press('b');c.press('b')
  c.go('Burn in');c.preset(1);c.press('a',after=60);assert VERSION not in c.text();c.press('b',after=60);assert ends(15),c.text();c.press('b')
  c.go('Slowdown');c.preset(1);c.press('a',after=60);assert VERSION not in c.text(),c.text();c.press('b',after=60);assert ends(16) and 'Share' in c.row(17),c.text()
  c.press('start',after=60);assert VERSION not in c.text(),c.text();c.press('b',after=60)
  c.go('Platform');c.press('a',after=200);assert ends(15 if cgb else 17),c.text();c.press('a',after=60);assert ends(16 if cgb else 17),c.text()
  c.press('select',after=60);assert ends(16 if cgb else 17),c.text();c.press('b',after=60);c.press('b',after=60)
  c.go('Report');c.press('a',after=900)
  for page in '123':assert ends(16) and page+'/3' in c.row(4),c.text();c.press('select',after=60)
  c.press('a',after=60);c.press('down');c.press('a',after=900);assert 'Nothing written' in c.row(15) and ends(16),c.text();c.press('b',after=60)
  c.go('Printer');c.preset(1);c.press('a',after=200);assert ends(17),c.text();c.press('select',after=60);assert VERSION not in c.text(),c.text()
  c.press('a',after=400);assert ends(16) and 'Did not finish' in c.row(17),c.text();c.press('b',after=60)
  if 'Big ROM' in c.order:c.go('Big ROM');c.press('a',after=60);c.press('a',after=900);assert ends(15),c.text();c.press('select',after=40);assert ends(17) and '2/2' in c.row(4),c.text()
  if 'Big ROM' in c.order:
   # Read again from each page: the last result's version is off the screen while it reads.
   for page in '21':
    if page=='1':assert ends(15),c.text()
    c.p.button_press('a');reading=0
    for frame in range(900):
     if frame==8:c.p.button_release('a')
     c.tick()
     if 'B: stop' in c.row(15):reading+=1;assert VERSION not in c.text(),(page,frame,c.text())
    assert reading>20 and ends(15),(page,reading,c.text())
   c.press('b',after=60)
  c.go('Link');c.press('a',after=60);c.press('a',after=60);c.press('a',after=90);assert VERSION not in c.text(),c.text();c.press('b',after=60);assert f'Stop {VERSION}' in c.row(17),c.text();c.leave()
  if cgb:c.go('Infrared');c.preset(1);assert ends(17),c.text();c.press('b')
  if 'Clock' in c.order:c.go('Clock');c.preset(1);assert ends(17),c.text();c.press('b')
  c.close()

def sram_results(variant):
 c=Cart(ROMS[variant]);sram_run(c,1);until(c,'SRAM result')
 assert 'Unknown' in c.row(6) and status(c)=='Write first',c.text()
 # With no failure the second page has nothing to list.
 def none():c.press('select');seen(c,'2/3','None');unseen(c,'Bank','Expected');c.press('select');c.press('select')
 none();c.press('b');c.press('b')
 # A stopped write says what it did.
 c.go('SRAM');c.preset(2);c.press('a');c.press('down');c.press('a',after=20);c.press('b',after=40)
 assert 'Unknown' in c.row(6) and status(c)=='Part erased',c.text();none();c.press('b');c.press('b')
 # Bank check writes: its Pass is not the Pass of a record that outlived a restart.
 sram_run(c,2);until(c,'SRAM result',9000);written=status(c);assert 'Pass' in c.row(6) and written!='After a restart',c.text();none();c.press('b');c.press('b')
 sram_run(c,1);until(c,'SRAM result',9000);assert 'No cycle' in c.row(6) and status(c)=='Turn off and on',c.text();none()
 again(c);sram_run(c,1);until(c,'SRAM result',9000);assert 'Pass' in c.row(6) and status(c)=='After a restart',c.text();none()
 # Nothing on the page claims the power was off or that a battery works.
 unseen(c,'attery','ower','FRAM')
 c.p.memory[0,0xa123]^=1;c.press('b');c.press('b');sram_run(c,1);until(c,'SRAM result',9000);assert 'Fail' in c.row(6) and status(c)!='After a restart',c.text()
 c.press('select');seen(c,'Bank','Offset');unseen(c,'None');c.close()

def retention(variant):
 c=Cart(ROMS[variant]);c.go('SRAM');c.preset(4);c.press('down')
 while c.get('ram_banks')>1:c.press('left')
 c.press('select');c.press('down')
 while c.row(8)[11:19].strip()!='1':c.press('left',2,4)
 c.press('a');c.press('down');c.press('a')
 until(c,'Pass 1/100',9000);until(c,'Pass 2/100',9000);c.press('b');c.close()

def burn_in(variant):
 c=Cart(ROMS[variant]);c.go('Burn in');c.preset(4);c.press('a')
 seen(c,'Not started','Write SRAM first');assert not c.get('burn_running'),'SRAM watch ran with nothing to watch'
 c.tick(600);unseen(c,'No error','Finished','Burn done','Pass');c.press('b')
 # Starting again from another page says the same.
 c.go('Burn in');c.preset(4);c.press('select');c.press('a');seen(c,'Not started','Write SRAM first');c.press('b')
 for key in ('a','start'):
  c.go('Burn in');c.preset(1);c.press('select');seen(c,'Work RAM');unseen(c,'Scratch','Rumble f')
  c.press('a',after=120);c.press('b',after=40);assert status(c)=='Stopped' and 'Finished' not in c.text(),c.text()
  c.press(key,after=40);assert 'Burn in' in c.row(4) and status(c)=='Ready',(key,'did not return to the settings',c.text());c.press('b')
 c.go('Burn in');c.preset(1);c.press('a');until(c,'Finished',5000);seen(c,'Burn done');unseen(c,'Stopped');c.close()

def clock(variant):
 if 'Clock' not in ORDER[variant]:return
 c=Cart(ROMS[variant]);c.go('Clock');c.preset(3);c.press('a');c.press('down');c.press('a',after=60);assert c.get('rtc_dirty')
 kept=lambda:bytes(c.p.memory[0,0xbff0:0xbfff])
 record=kept();assert record[:2]==b'RT';again(c);c.go('Clock');c.press('a')
 seen(c,'Restore RTC time?','A cut-off test','changed the clock');assert c.row(12)[3]!=' ','The question does not start on No'
 # No opens Live, which writes nothing, and the way back stays.
 c.press('a',after=60);assert 'Clock' in c.row(4) and c.get('rtc_mode')==0 and kept()==record,c.text()
 for _ in range(3):c.press('select')
 seen(c,'Pending')
 # The tests that write stay shut until the time is put back, so nothing overwrites the only copy of it.
 c.press('select');c.press('select');c.press('right');c.press('right');assert c.get('rtc_mode')==2;c.press('a',after=60)
 seen(c,'Restore RTC time?');c.press('a',after=60);assert not c.get('rtc_dirty') and kept()==record,c.text()
 c.press('b');c.go('Clock');c.press('a');seen(c,'Restore RTC time?');c.press('down');c.press('a',after=60);seen(c,'Clock presets');assert kept()[:2]!=b'RT';c.close()

def link(variant):
 for cgb in (True,False):
  c=Cart(ROMS[variant],cgb);c.go('Link');c.press('a',after=60)
  if not cgb:
   # Fast link and double speed need a Game Boy Color, whatever the preset asks for.
   c.press('down');c.press('down')
  c.press('a',after=60);seen(c,'Link setup','1/2','Hold A+B+Sel+Start')
  if not cgb:assert not c.get('fast') and not c.get('double_cpu'),'A preset set a speed this console lacks'
  for _ in range(3):c.press('down')
  for _ in range(3):
   c.press('right');assert ('CGB fast' in c.row(12))==bool(c.get('fast')) and (cgb or not c.get('fast')),(cgb,c.row(12))
  while c.get('fast'):c.press('right')
  c.press('select');seen(c,'2/2','CPU','Hold A+B+Sel+Start');c.press('select');seen(c,'1/2')
  c.press('a',after=60);assert c.get('running'),'A did not start';seen(c,'Waiting for')
  c.press('b',after=40);assert not c.get('running');seen(c,'Link stopped');assert status(c)=='Stopped' and c.row(17).strip().startswith('Stop '),c.text();unseen(c,'Waiting');c.leave()
  if cgb:
   # Double speed is kept like every other setting.
   c.go('Link');c.press('a',after=60);c.press('a',after=60);c.press('select')
   while not c.get('double_cpu'):c.press('right')
   c.leave();c.go('Link');c.press('a',after=60);seen(c,'Continue');c.press('a',after=60);assert c.get('double_cpu'),'Continue forgot the CPU setting'
  c.close()

def rumble(variant):
 if 'Rumble' not in ORDER[variant]:return
 c=Cart(ROMS[variant]);c.go('Rumble');c.press('a',after=100);lines=set()
 for _ in range(90):c.tick(8);lines.add(c.row(17).strip())
 assert {'Hold Sel: timing','Hold A+B+Sel+Start'}<=lines,lines
 for key in ('right','right','up','up'):c.press(key,after=60)
 state=lambda:bytes(c.p.memory[0xc000:0xc006])+bytes(c.p.memory[0xc018:0xc01f])
 set_by_hand=state();picture=[c.row(y) for y in range(5,15)];c.leave();c.go('Audio');c.preset(1);c.press('a',after=60);c.press('b',after=60)
 c.go('Rumble');c.press('a',after=100);assert state()==set_by_hand and [c.row(y) for y in range(5,15)]==picture,(state().hex(),set_by_hand.hex(),c.text());c.close()
 again_=Cart(ROMS[variant]);again_.go('Rumble');again_.press('a',after=100);assert bytes(again_.p.memory[0xc000:0xc006])!=set_by_hand[:6],'The first visit opened on settings of a later one';again_.close()

def display(variant):
 for cgb,names in ((True,('White','Red','Green','Blue','Black','Gray')),(False,('White','Black','Gray'))):
  c=Cart(ROMS[variant],cgb);c.go('Display');c.preset(1);c.press('down');found=[]
  for _ in range(12):found.append(c.row(8)[11:19].strip());c.press('right')
  assert set(found)==set(names) and len(names)==next(n for n in range(1,12) if found[n]==found[0]),(cgb,found);c.close()

def platform(variant):
 c=Cart(ROMS[variant]);c.go('Platform');c.press('a',after=120);line=c.row(17).strip()
 assert '/13' not in c.text() and 'found' in line and ('likely' in line)==(not line.startswith('0')),line;c.close()

def menu(variant):
 version='v'+(ROOT/'VERSION').read_text().strip()
 for cgb in (True,False):
  c=Cart(ROMS[variant],cgb);labels=[]
  pages=(len(c.order)+3)//4
  for page in range(pages):
   while c.get('selected_test')!=page*4:c.press('right')
   assert version in c.row(17) and f'{page+1} of {pages}' in c.row(17) and pyboy_header(c.p,cgb),c.row(17)
  c.close()
 order=ORDER[variant];assert order[:2]==['Platform','Report'],order
 assert ('Cart LED' in order)==(base(variant)!='mbc3') and ('Clock' in order)==(base(variant)=='mbc3') and ('Rumble' in order)==(base(variant)=='mbc5'),order

def led(variant):
 if 'Cart LED' not in ORDER[variant]:return
 c=Cart(ROMS[variant]);c.go('Cart LED');c.preset(1);seen(c,'R, G, B in turn');c.close()

def printer(variant):
 c=Cart(ROMS[variant]);c.go('Printer');c.preset(1);c.press('a',after=200)
 for page in range(3):
  assert c.row(15).rstrip()[-1]=='#' and '  #' not in c.row(15)[2:],('The border has a gap',c.row(15));c.press('select')
 c.close()

CHECKS=(warnings,mode_and_note,version_on_results,sram_results,retention,burn_in,clock,link,rumble,display,platform,menu,led,printer)
def main():
 a=argparse.ArgumentParser();a.add_argument('variant',nargs='?',choices=list(ROMS));args=a.parse_args();failures=0
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(check.__name__,variant,pool.submit(check,variant)) for variant in ([args.variant] if args.variant else ROMS) for check in CHECKS]
  for name,variant,run in runs:
   try:run.result()
   except Exception as error:failures+=1;print('FAILED',name,variant,type(error).__name__,str(error.args)[:900],flush=True)
 assert not failures,f'{failures} of {len(runs)} failed'
 print(f'{len(runs)} runs: every question that erases warns first, results say what they prove, settings stay, and no release or console is offered what it lacks')

if __name__=='__main__':main()
