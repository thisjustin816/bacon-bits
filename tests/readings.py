"""Results the instruments must not claim: a dead clock that holds, a ROM that was
half read, a lost SRAM record, a stopped check that passes. Also LED timing, the
colors on a monochrome screen, titles that must follow the page under them, held
buttons on number settings, and Grid's narrowest width.
--build names another build folder, so the same cases can be run on an older ROM."""
from pathlib import Path
import argparse,concurrent.futures
from cart import Cart,ROOT
a=argparse.ArgumentParser();a.add_argument('--build',type=Path,default=ROOT/'build');a.add_argument('cases',nargs='*');args=a.parse_args()
MBC5=args.build/'bacon-bits.gbc';MBC3=args.build/'mbc3/bacon-bits.gbc'
def wait(c,done,frames):
 for _ in range(frames//8):
  if done():return
  c.tick(8)
 raise AssertionError(('Timed out',c.text()))
def write_record(c):
 """Write all eight banks, which leaves a record for Burn In to watch."""
 c.go('SRAM');c.preset(2);c.press('down');c.press('right');c.press('a');c.press('down');c.press('a')
 wait(c,lambda:'SRAM result' in c.row(4),9000);c.tick(8);assert 'Pass' in c.row(6),c.text();c.press('b');c.press('b')
def clock(preset,read=None):
 """Run a clock test; read replaces every register read, as on a cartridge whose clock never answers."""
 c=Cart(MBC3);c.go('Clock');c.preset(preset)
 if read is not None:
  code=bytes([0xea,0,0x40]+[0]*8+[0xfa,0,0xa0,0xc9]);at=MBC3.read_bytes().index(code)
  def answer(_):c.p.register_file.A=read
  c.p.hook_register(at//16384,at%16384+0x4000+14,answer,None)
 c.press('a')
 if preset>=3:c.press('down');c.press('a')
 return c
def clock_dead():
 for preset,verdict in ((1,'No tick yet'),(2,'No tick yet'),(3,'Halt not set'),(4,'No wrap yet')):
  c=clock(preset,0);c.tick(800);assert verdict in c.row(15),(preset,c.row(15));c.close()
def clock_alive():
 for preset,verdict in ((1,'Tick observed'),(2,'Latch held'),(3,'Halt held'),(4,'Rollover seen')):
  c=clock(preset);c.tick(800);assert verdict in c.row(15),(preset,c.row(15));c.close()
def clock_minute():
 """Sixty seconds end on the second they began on, which still counts as movement."""
 c=Cart(MBC3);c.go('Clock');c.preset(2);c.press('select');c.press('down')
 while c.get('rtc_window',2)<60:c.press('right',2,2)
 c.press('a');wait(c,lambda:not c.get('rtc_running'),4000);c.tick(40);assert 'Latch held' in c.row(15),c.text();c.close()
def clock_title():
 for keys in (('a',),('down','a')):
  c=Cart(MBC3);c.go('Clock');c.preset(3);c.press('a');assert 'Confirm' in c.row(4)
  for key in keys:c.press(key)
  c.tick(40);assert 'Clock' in c.row(4) and 'Confirm' not in c.row(4),c.text()
  assert 'Yes' not in c.text() and c.row(9)[5:7]!='No',c.text();c.close()
def burn_partial():
 c=Cart(MBC5);c.go('Burn in');c.preset(1);c.press('down');c.press('left');c.press('a');c.tick(200);c.press('b');c.press('select')
 assert not c.get('burn_cycles',4) and 'Partial' in c.row(6),c.text();c.close()
 c=Cart(MBC5);c.go('Burn in');c.preset(1);c.press('down');c.press('right');c.press('a')
 wait(c,lambda:c.get('burn_cycles',4),4000);c.press('b');c.press('select');assert 'No error' in c.row(6),c.text();c.close()
def burn_record():
 c=Cart(MBC5);write_record(c);c.go('Burn in');c.preset(4);c.press('a')
 wait(c,lambda:c.get('burn_ram_status')==2,6000);assert not c.get('burn_errors',4)
 good=c.p.memory[0,0xbfe6];c.p.memory[0,0xbfe6]=good^255
 try:wait(c,lambda:c.get('burn_errors',4),8000)
 except AssertionError:raise AssertionError(('A damaged record went unreported',c.text()))
 first=tuple(c.get('burn_first_'+n,s) for n,s in (('kind',1),('bank',1),('offset',2),('expected',2),('read',2)))
 assert first==(3,0,0x1fe6,good,good^255) and c.get('burn_ram_status')==3,first;c.close()
def burn_title():
 c=Cart(MBC5);write_record(c);c.go('Burn in');c.preset(4)
 for _ in range(3):c.press('down')
 c.press('right');c.press('a');wait(c,lambda:c.get('burn_ram_status')==2,6000);c.press('select');assert 'No failure' in c.row(4)
 c.p.memory[2,0xa500]^=1;wait(c,lambda:c.get('burn_errors',4),8000);c.tick(60)
 assert 'SRAM failure' in c.row(4),c.text();c.close()
def sram_stop():
 c=Cart(MBC5);c.go('SRAM');c.preset(4);c.press('a');c.press('down');c.press('a')
 wait(c,lambda:'Pause' in c.row(7),9000);c.press('b');assert 'Stopped' in c.row(6),c.text();c.close()
def sram_delay():
 """The pause separates passes, so one pass with a 30 second delay ends at once."""
 c=Cart(MBC5);c.go('SRAM');c.preset(4)
 for _ in range(3):c.press('down')
 c.press('left');c.press('left');assert ' 1 ' in c.row(12),c.text()
 c.press('a');c.press('down');c.press('a');wait(c,lambda:c.get('ram_checked',4)==65504,9000)
 c.tick(60);assert 'SRAM result' in c.row(4) and 'Pass' in c.row(6),c.text();c.close()
def led_period():
 for cgb in (True,False):
  for frames in (1,2,3):
   c=Cart(MBC5,cgb=cgb);c.go('Cart LED');c.preset(1);c.press('select');c.press('up')
   for _ in range(60-frames):c.press('left',2,2)
   assert ' %d '%frames in c.row(12),c.text();c.press('select')
   seen=[];at=c.syms['_led_send'];c.p.hook_register(at>>16,at&65535,lambda _:seen.append(c.p.frame_count),None)
   c.press('a');c.tick(120);gaps={b-a for a,b in zip(seen[4:],seen[5:])};assert gaps=={frames},(cgb,frames,gaps);c.close()
def led_order():
 """Red, green and blue keep their order past the step where a byte counter wraps."""
 c=Cart(MBC5);c.go('Cart LED');c.preset(1);c.press('select');c.press('up')
 for _ in range(57):c.press('left',2,2)
 c.press('select');c.press('a');last=None;steps=0
 for _ in range(3*270):
  c.tick();now=tuple(c.p.memory[c.syms['_led_sent']+i] for i in range(3))
  if last and now!=last:
   assert now==last[-1:]+last[:-1],(steps,last,now);steps+=1;held=0
  held=0 if now!=last else held+1;assert held<3,(steps,'one color repeated');last=now
 assert steps>255,steps;c.close()
def display_mono():
 c=Cart(MBC5,cgb=False);c.go('Display');c.preset(1);c.press('left',after=30)
 c.press('left',after=30);assert 'Solid' in c.row(6),c.text();c.press('down');levels=[]
 for _ in range(3):
  c.press('a',after=140);normal=c.p.screen.image.convert('L').getpixel((80,72))
  c.press('select',after=10);assert c.p.screen.image.convert('L').getpixel((80,72))==0,'Inverted Solid is not black'
  c.press('select',after=10);levels.append(normal);c.press('b',after=40);c.press('right')
 white,black,gray=levels;assert white==255 and black==0 and 255>gray>0,levels
 assert 'White' in c.text(),c.text();c.close()
def probe_title():
 c=Cart(MBC5);c.go('Platform');c.press('a',after=60);c.press('a',after=60);c.press('a')
 for _ in range(13):
  name,verdict=c.row(7)[2:13],c.row(7)[13:18];assert verdict in (' Pass',' Fail'),c.row(7);assert name.strip();c.press('right')
 c.close()
def rumble_name():
 """A preset name clears the motor drawing by a cell when it is short enough to."""
 c=Cart(MBC5);c.go('Rumble');c.press('a',after=60)
 for _ in range(3):c.press('b')
 seen=set()
 for _ in range(10):
  row=c.row(9);name=row[8:19].strip();seen.add(name);assert len(name)>10 or row[8]==' ',row;c.press('up')
 assert len(seen)==10,seen;c.close()
def hold(c,key,read,target,frames):
 """Hold one button until a reading arrives, then require it to stop on release."""
 c.p.button_press(key)
 for n in range(frames):
  c.tick()
  if read()==target:break
 c.p.button_release(key);c.tick(20);value=read();c.tick(60)
 assert n<frames-1 and read()==value,(key,read(),target,n);return n
def repeat():
 """Holding a direction reaches the far end of the long settings, and a short press still moves one."""
 c=Cart(MBC3);c.go('Clock');c.preset(1);c.press('select');c.press('down');c.press('down');day=lambda:c.get('rtc_day',2)
 assert day()==511;c.press('left');assert day()==510;hold(c,'left',day,0,1300);hold(c,'right',day,511,1300)
 for _ in range(2):c.press('up')
 mode=c.get('rtc_mode');c.press('right',120);assert c.get('rtc_mode')==(mode+1)%4,'A held button cycled a choice';c.close()
 c=Cart(MBC5);c.go('Cart LED');c.preset(1);c.press('select');red=lambda:c.get('led_red');hold(c,'left',red,0,700);hold(c,'right',red,255,700);c.close()
 for test,preset,keys,name,size,key,target in (('SRAM',2,('select',),'ram_seed',2,'right',300),('Display',1,('select','down'),'display_interval',1,'right',60),
   ('Infrared',2,('select','down','down','down'),'ir_period',1,'right',240),('Flicker',1,('select',),'flicker_a',1,'right',60),('Slowdown',1,(),'slow_load',1,'right',40),('Printer',1,('down',),'prn_pause',1,'right',25)):
  c=Cart(MBC5);c.go(test);c.preset(preset)
  for k in keys:c.press(k)
  hold(c,key,lambda:c.get(name,size),target,900);c.close()
def burn_hours():
 """The run time keeps to its five columns: minutes, then hours, then whole hours."""
 c=Cart(MBC5);c.go('Burn in');c.preset(2);c.press('right');c.press('right');c.press('a');at=c.syms['_burn_seconds']
 for seconds,text in ((3540,'59:00'),(3600,'1h00'),(359940,'99h59'),(360000,'100h'),(3600000,'1000h')):
  for i in range(4):c.p.memory[at+i]=seconds>>8*i&255
  c.tick(50);shown=c.row(6)[14:19].strip();assert shown[:len(text)-1]==text[:-1] and c.row(6)[9:14]==' Run ' and not c.row(6)[19].isalnum(),(seconds,c.row(6))
 c.close()
def grid_width():
 c=Cart(MBC5);c.go('Display');c.preset(1);c.press('left',after=30);assert 'Grid' in c.row(6) and ' 2 px' in c.row(10),c.text()
 c.press('a',after=140);im=c.p.screen.image.convert('L');line=[im.getpixel((x,1))>200 for x in range(8)]
 assert line==[False,True]*4,line;c.press('b',after=40)
 for _ in range(2):c.press('down')
 seen=[]
 for key in ['right']*4+['left']*4:c.press(key);seen.append(int(c.row(10)[11:19].split()[0]))
 assert seen==[4,8,16,2,16,8,4,2],seen
 for _ in range(2):c.press('up')
 c.press('right',after=30);assert 'Checker' in c.row(6) and ' 2 px' in c.row(10),c.text();c.close()
CASES={n:f for n,f in list(globals().items()) if callable(f) and n in 'burn_hours clock_dead clock_alive clock_minute clock_title burn_partial burn_record burn_title sram_stop sram_delay led_period led_order display_mono probe_title rumble_name repeat grid_width'.split()}
def run(name):
 try:CASES[name]();return name,None
 except AssertionError as e:return name,str(e)
if __name__=='__main__':
 failed=[]
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  for name,error in pool.map(run,args.cases or CASES):
   print(name,'FAIL '+error[:700] if error else 'passed',flush=True)
   if error:failed.append(name)
 if failed:raise SystemExit('Failed: '+', '.join(failed))
 print('Readings: every result is backed by what was read, and stopped or partial checks say so')
