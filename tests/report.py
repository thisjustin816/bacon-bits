"""Cart report: what it says about made-up cartridges, and that it writes nothing to any of them.

The answers run on PyBoy, whose mappers follow the header, so a copy of the ROM
with another save size code is a cartridge that holds that much. The write
check runs on the pure-Python copy in two_consoles.py, which can log every
write that reaches the cartridge and stand in for clocks PyBoy does not have.
"""
from pathlib import Path
import binascii,random,shutil,sys,tempfile
from cart import ORDER,ROMS,Cart,base,place,symbols
from two_consoles import pyboy_module,run_frames
from two_consoles import press as pure_press

BANKS={name:{'mbc5':8,'mbc3':4,'sram128':16}[base(name)] for name in ROMS}
KIND={name:{'mbc5':'For MBC5 64K motor','mbc3':'For MBC3 32K clock','sram128':'For MBC5 128K RAM'}[base(name)] for name in ROMS}
CODE={1:2,4:3,8:5,16:4}
def seen(different,asked):
 """What the page says when that many banks held different bytes."""
 return f'All {asked*8}K' if different==asked else f'{different*8} KB+'

def sums(rom):
 """Put the header and bank checksums right after a change to the image."""
 value=0
 for byte in rom[0x134:0x14d]:value=(value-byte-1)&255
 rom[0x14d]=value;rom[0x14e:0x150]=((sum(rom)-rom[0x14e]-rom[0x14f])&0xffff).to_bytes(2,'big')
 data=rom[:0x14e]+rom[0x150:0x4000];rom[0x1c000:0x1c002]=binascii.crc_hqx(bytes(data),0xffff).to_bytes(2,'little')
def image(variant,*,held=None,change=None,past=None):
 """The release ROM on a cartridge with held save banks, one changed byte, or a second half."""
 rom=bytearray(ROMS[variant].read_bytes())
 if held:rom[0x149]=CODE[held]
 if past:rom[0x148]=3
 sums(rom)
 if change:rom[change]^=1
 if past:rom+=past(bytes(rom))
 return bytes(rom)
def fill(bank_bytes,banks,seed=5):
 rng=random.Random(seed);return [bytes(rng.randrange(256) for _ in range(bank_bytes)) for _ in range(banks)]

class Report(Cart):
 def __init__(self,variant,saves=(),**how):
  self.folder_=tempfile.TemporaryDirectory();path=Path(self.folder_.name)/'fake.gbc'
  path.write_bytes(image(variant,**how));shutil.copy(ROMS[variant].with_suffix('.noi'),path.with_suffix('.noi'))
  super().__init__(path,variant=variant);self.variant=variant;self.held=how.get('held') or BANKS[variant]
  for bank,data in enumerate(saves[:self.held]):self.p.memory[bank,0xa000:0xc000]=list(data)
  assert self.save()[:len(saves)]==list(saves[:self.held]);self.go('Report')
 # PyBoy refuses to read a slice that ends at $C000.
 def save(self):return [bytes(self.p.memory[bank,0xa000:0xbfff])+bytes([self.p.memory[bank,0xbfff]]) for bank in range(self.held)]
 def until(self,words,limit=2000):
  for _ in range(limit):
   if words in self.row(15):return self.tick(8)
   self.tick()
  raise AssertionError((self.variant,'never showed',words,self.text()))
 def field(self,name):
  for y in range(5,15):
   if self.row(y)[2:11].strip()==name:return self.row(y)[11:19].strip()
  raise AssertionError((self.variant,name,self.text()))
 def check(self):self.press('a',after=2);self.until('A: read save RAM')
 def read(self):
  self.press('a');assert 'Read save RAM?' in self.text() and 'Nothing is written' in self.row(8),self.text()
  self.press('down');self.press('a',after=2);self.until('Nothing written')
 def letters(self):
  self.press('select');assert '2/3' in self.row(4)
  first=8 if BANKS[self.variant]>8 else 10
  got=''.join(self.row(first+k//4)[3+k%4] for k in range(BANKS[self.variant]))
  assert self.row(9)[10:18].strip()==self.size,(self.text(),self.size);return got
 def answer(self):self.check();self.read();self.size=self.field('Save RAM');return self.size,self.letters()
 def done(self):self.close();self.folder_.cleanup()

def expect(variant,label,want,saves=(),**how):
 c=Report(variant,saves,**how);before=c.save()
 try:
  got=c.answer();assert got==want,(variant,label,got,want)
  assert c.save()==before,(variant,label,'save memory changed')
  at=c.syms['_bb_shared'];assert not any(c.p.memory[at:at+128]),(variant,label,'save bytes stayed in work RAM')
 finally:c.done()

def answers(variant):
 n=BANKS[variant];names='ABCDEFGHIJKLMNOP';data=fill(0x2000,16);empty=b'\xff'*0x2000
 # A cartridge that holds less repeats its banks; one that holds as much or more keeps them apart.
 for held in (1,4,8,16):
  apart=min(held,n);expect(variant,f'{held} banks held',(seen(apart,n),''.join(names[k%apart] for k in range(n))),data[:held],held=held)
 # Banks of their own that hold the same bytes read exactly like one bank that repeats, so neither gets a
 # size, only the least that was seen.
 expect(variant,'every bank the same',('8 KB+','A'*n),[data[0]]*n,held=n);expect(variant,'one bank repeating',('8 KB+','A'*n),data[:1],held=1)
 expect(variant,'alternate banks the same',('16 KB+','AB'*(n//2)),[data[k%2] for k in range(n)],held=n)
 expect(variant,'two halves the same',(seen(n//2,n),names[:n//2]*2),[data[k%(n//2)] for k in range(n)],held=n)
 # Nearly empty banks: one byte apart is enough, and one byte alike is not.
 def nearly(at):bank=bytearray(empty);bank[at]=0x5a;return bytes(bank)
 expect(variant,'one byte each, all different',(seen(n,n),names[:n]),[nearly(0x100+k*0x1d3) for k in range(n)],held=n)
 expect(variant,'one byte each, all the same',('8 KB+','A'*n),[nearly(0x100)]*n,held=n)
 # Memory that is empty reads like memory that is not there.
 for value in (0xff,0):expect(variant,f'all {value:02x}',('Unknown','-'*n),[bytes([value])*0x2000]*16,held=max(n,4))
 expect(variant,'only bank 0 in use',('8 KB+','A'+'-'*(n-1)),[data[0]]+[empty]*15,held=n)
 expect(variant,'two banks in use',('16 KB+','AB'+'-'*(n-2)),data[:2]+[empty]*14,held=n)
 # A blank bank may not be there at all, so only the bank in use counts.
 expect(variant,'only the last bank in use',('8 KB+','-'*(n-1)+'A'),[empty]*(n-1)+[data[0]],held=n)
 # Full memory whose banks hold the same bytes by chance is not told apart by its sums alone.
 swapped=bytearray(data[0]);swapped[0x1100],swapped[0x1101]=swapped[0x1101],swapped[0x1100]
 assert bytes(swapped)!=data[0];expect(variant,'two banks one swap apart',(seen(n,n),names[:n]),[data[0],bytes(swapped)]+data[2:n],held=n)
 late=bytearray(empty);late[0x1fff]=0;expect(variant,'one byte in use',('8 KB+','-'*(n-1)+'A'),[empty]*(n-1)+[bytes(late)],held=n)

def rom_checks(variant):
 # A large release fills every bank number its mapper has, and calls its own eight the program.
 label='ROM' if base(variant)==variant else 'Program'
 c=Report(variant);c.check();assert c.field(label)=='8/8 good' and c.field('Past ROM')==('Similar' if base(variant)==variant else 'None') and KIND[variant] in c.row(17),c.text();c.done()
 for bank,offset in ((0,0x3f00),(3,0),(7,0x3fff)):
  c=Report(variant,change=bank*0x4000+offset);c.check();assert c.field(label)=='7/8 good' and f'ROM bank {bank} differs' in c.row(17),(bank,c.text());c.done()
 if base(variant)!=variant:return
 # A file twice the size: the same again, all $FF, and one changed bank.
 changed=lambda at:lambda rom:rom[:0x4000*5+at]+bytes([rom[0x4000*5+at]^1])+rom[0x4000*5+at+1:]
 other=lambda rom:rom[:0x4000*5]+bytes(0x4000)+rom[0x4000*6:]
 for case,past,want in (('copy',lambda rom:rom,'Similar'),('blank',lambda rom:b'\xff'*len(rom),'Bank 8'),('one bank',other,'Bank 13'),
   # The sample is 32 bytes, 64 apart, from $0800 of each bank. It finds a change in one of them and misses one beside it.
   ('sampled byte',changed(0x0fc0),'Bank 13'),('byte beside a sample',changed(0x0fc1),'Similar'),('byte past the sample',changed(0x2000),'Similar')):
  c=Report(variant,past=past);c.check();assert c.field(label)=='8/8 good' and c.field('Past ROM')==want,(case,c.text());c.done()

def bounced(c,key):
 c.p.button_press(key);c.tick(8);c.p.button_release(key);c.tick(1);c.p.button_press(key);c.tick(8);c.p.button_release(key);c.tick(24)
def controls(variant):
 """Stop, retry, the No default and the way out."""
 label='ROM' if base(variant)==variant else 'Program'
 data=fill(0x2000,16);c=Report(variant,data[:BANKS[variant]]);before=c.save()
 c.press('a',after=20);assert c.field(label)!='8/8 good';c.press('b');assert c.field(label)=='Stopped' and c.field('Past ROM')=='Stopped' and 'Stopped' in c.row(15),c.text()
 c.press('a',after=2);c.until('A: read save RAM');assert c.field(label)=='8/8 good'
 c.press('a');c.press('a');assert c.field('Save RAM')=='Not read' and 'A: read save RAM' in c.row(15),'No read the save memory'
 c.press('a');c.press('down');c.press('a',after=20);assert 'Reading' in c.row(15);c.press('b');c.tick(10);assert c.field('Save RAM')=='Stopped',c.text()
 assert c.save()==before
 # A bouncing B reads as released for a frame; the press that stops a read must not also leave.
 c.press('a');c.press('down');c.press('a',after=20);bounced(c,'b');assert c.field('Save RAM')=='Stopped',c.text()
 bounced(c,'select');assert '2/3' in c.row(4),c.text();c.press('select');c.press('select')
 c.read();assert c.field('Save RAM')==seen(BANKS[variant],BANKS[variant])
 c.press('select');c.press('select');assert 'Not readable' in c.row(4) and 'Flash chip size' in c.text() and 'Battery' in c.text()
 c.press('select');assert '1/3' in c.row(4);c.press('b');c.tick(60);assert c.get('selected_test')==place(variant,'Report') and 'of 4' in c.row(17),c.text()
 assert c.save()==before;c.done()

class Traced:
 """One console on the pure-Python copy, logging every write to the cartridge."""
 def __init__(self,variant,saves):
  self.pb=pyboy_module().PyBoy(str(ROMS[variant]),window='null',sound_emulated=False,cgb=True)
  self.pb.set_emulation_speed(0);self.pb.mb.lcd.disable_renderer=True;self.variant=variant;self.syms=symbols(ROMS[variant])
  self.cart=self.pb.mb.cartridge;self.log=[];self.motor=False;self.reads=[]
  for bank,data in enumerate(saves):
   for k,byte in enumerate(data):self.cart.rambanks[bank,k]=byte
  inner=self.cart.setitem
  def setitem(address,value):self.log.append((address,value));inner(address,value)
  self.cart.setitem=setitem;run_frames(self.pb,240)
  for _ in range(place(variant,'Report')):self.press('right')
  assert self.pb.memory[self.syms['_selected_test']]==place(variant,'Report')
 def press(self,key):pure_press(self.pb,key)
 def row(self,y):return ''.join(chr(t+32) if t<96 else '#' for t in self.pb.memory[0,0x9800+y*32:0x9814+y*32])
 def until(self,words,limit=1500):
  for _ in range(limit):
   if words in self.row(15):return run_frames(self.pb,8)
   run_frames(self.pb,1)
  raise AssertionError((words,[self.row(y) for y in range(18)]))
 def save(self):return bytes(self.cart.rambanks)
 def report(self):
  """The whole report, with every page, a stopped read and a second one."""
  self.press('a');self.until('A: read save RAM');self.press('a');self.press('down');self.press('a');run_frames(self.pb,30);self.press('b');run_frames(self.pb,8)
  assert 'Stopped' in self.row(10),self.row(10)
  self.press('a');self.press('down');self.press('a');self.until('Nothing written')
  size=self.row(10)[11:19].strip();clock=self.row(12)[11:19].strip()
  for _ in range(3):self.press('select')
  self.press('b');run_frames(self.pb,40);return size,clock

def faults(variant,log):
 """Every logged write that a read-only report must not make."""
 bad=[(hex(at),value) for at,value in log if at>=0x6000]
 bad+=[(hex(at),value) for at,value in log if at<0x2000 and value not in (0,0x0a)]
 if base(variant)=='mbc5':bad+=[(hex(at),value) for at,value in log if 0x4000<=at<0x6000 and value&0xf8]
 return bad

def no_writes(variant):
 data=fill(0x2000,16);t=Traced(variant,data[:BANKS[variant]]);before=t.save();t.log.clear()
 size,clock=t.report();log=t.log[:]
 assert size==seen(BANKS[variant],BANKS[variant]),size
 assert not faults(variant,log),(variant,faults(variant,log)[:8]);assert t.save()==before,'save memory changed'
 assert not t.cart.rambank_enabled and t.cart.rambank_selected==0,'the save memory gate was left on'
 opened=sum(at<0x2000 and value==0x0a for at,value in log);assert opened>BANKS[variant]*32,opened
 # The same check has to catch the instruments that do write.
 t.log.clear()
 for _ in range(place(variant,'SRAM')-place(variant,'Report')):t.press('right')
 assert t.pb.memory[t.syms['_selected_test']]==place(variant,'SRAM')
 for key in ('a','down','a','a','down','a'):t.press(key)
 run_frames(t.pb,20)
 caught=faults(variant,t.log);assert any(int(at,16)>=0xa000 for at,_ in caught),(variant,'the write check missed the SRAM test',[t.row(y) for y in range(18)])
 t.pb.stop(save=False)
 print(f'{variant}: {len(log)} cartridge writes, all to the gate and bank registers; the gate opened {opened} times and closed again; the SRAM test trips the same check')

def clocks():
 """Clocks that PyBoy does not have, seen through the registers alone."""
 state={}
 def run(reading):
  t=Traced('mbc3',fill(0x2000,4));inner=t.cart.getitem;start=t.pb.frame_count
  def getitem(address):
   bank=t.cart.rambank_selected
   if 0xa000<=address<0xc000 and t.cart.rambank_enabled and bank>=8:return reading(bank-8,t.pb.frame_count-start)
   return inner(address)
  t.cart.getitem=getitem;t.log.clear();size,clock=t.report()
  assert size=='All 32K' and not faults('mbc3',t.log),(size,clock);t.pb.stop(save=False);return clock
 held=[41,7,13,200,0]
 cases=(('latched time',lambda k,f:held[k],'Found'),('unlatched time',lambda k,f:(f//60)%60 if k==0 else held[k],'Running'),
  ('no clock',lambda k,f:0xff,'No reply'),('all zero',lambda k,f:0,'Unknown'),('not a time',lambda k,f:0x7f,'No reply'))
 for label,reading,want in cases:
  got=run(reading);assert got==want,(label,got,want)
 print('mbc3 clock: '+', '.join(f'{label} reads {want}' for label,_,want in cases))

def unsteady(variant):
 """A bank that reads differently the second time gets no size."""
 t=Traced(variant,fill(0x2000,16));inner=t.cart.getitem;count=[0]
 def getitem(address):
  if address==0xa123 and t.cart.rambank_enabled and t.cart.rambank_selected==1:count[0]+=1;return count[0]&255
  return inner(address)
 t.cart.getitem=getitem;size,_=t.report();assert size=='Unsteady',size;t.pb.stop(save=False)

if __name__=='__main__':
 names=sys.argv[1:] or [*ROMS,'clocks']
 for name in names:
  if name=='clocks':clocks();continue
  answers(name);rom_checks(name);controls(name)
  print(f'{name}: ROM checks, banks that differ, match, repeat or are blank, near copies, stop, retry and the No default passed')
  no_writes(name);unsteady(name)
