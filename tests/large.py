"""Big ROM: every bank read at its edges, and what a cartridge with a bad line, a small chip or a damaged byte shows.

A made-up cartridge is a copy of the ROM whose file order is what the broken
cartridge would answer. The expected numbers are worked out here from the bank
number, not from the generator that filled the ROM.
"""
from pathlib import Path
import shutil,sys,tempfile
from cart import Cart,ROMS,place
SIZE=0x4000
BANKS={'mbc3_2m':128,'mbc5_8m':512}
SPACE={'mbc3_2m':'2 MiB, 128 banks','mbc5_8m':'8 MiB, 512 banks'}
LINES={128:7,512:9}

def rebank(rom,answer):
 """The image a cartridge gives when bank n reads as answer(n); the program's eight stay put."""
 return rom[:8*SIZE]+b''.join(rom[answer(n)*SIZE:(answer(n)+1)*SIZE] for n in range(8,len(rom)//SIZE))
def changed(rom,at):
 rom=bytearray(rom);rom[at]^=0x20;return bytes(rom)

class Large(Cart):
 def __init__(self,variant,image=None,cgb=True):
  self.hold_=tempfile.TemporaryDirectory();path=ROMS[variant]
  if image is not None:
   path=Path(self.hold_.name)/'fake.gbc';path.write_bytes(image);shutil.copy(ROMS[variant].with_suffix('.noi'),path.with_suffix('.noi'))
  super().__init__(path,cgb,variant=variant);self.variant=variant;self.banks=BANKS[variant];self.go('Big ROM')
  self.press('a');assert 'Big ROM' in self.row(4) and SPACE[variant] in self.row(17),self.text()
 def field(self,n):return self.row(6+2*n)[11:19].strip()
 def run(self,limit):
  self.press('a',after=2);assert self.field(3)=='Reading',self.text()
  for _ in range(limit):
   self.tick(10)
   if self.field(3)!='Reading':self.tick(4);return self.field(3)
  raise AssertionError(('Big ROM never finished',self.text()))
 def first(self):
  self.press('select');got=tuple(self.field(n) for n in range(3))+(self.row(15).strip('# '),);self.press('select');return got
 def done(self):self.close();self.hold_.cleanup()

def expect(variant,label,want,first,good=None,image=None,whole=False,cgb=True,limit=200):
 c=Large(variant,image,cgb)
 try:
  if whole:c.press('right');assert c.field(0)=='All data',c.text()
  got=c.run(limit);assert got==want,(variant,label,got,want,c.text())
  if good is not None:assert c.field(1)==f'{good}/{c.banks-8}',(variant,label,c.text())
  if want=='Pass':assert c.field(2)==f'{2*LINES[c.banks]}/{2*LINES[c.banks]}',(variant,label,c.text())
  assert c.first()==first,(variant,label,c.first(),first)
 finally:c.done()

def check(variant):
 rom=ROMS[variant].read_bytes();n=BANKS[variant];wrong='First wrong bank'
 clean=('-','-','-','None wrong')
 expect(variant,'good',"Pass",clean,n-8);expect(variant,'good, monochrome','Pass',clean,n-8,cgb=False)
 # A line stuck low answers with the bank that lacks its bit, and a line stuck high with the bank that has it.
 for k in range(LINES[n]):
  bit=1<<k
  for high in (False,True):
   answer=(lambda b:b|bit) if high else (lambda b:b&~bit)
   first=next(b for b in range(8,n) if answer(b)!=b)
   expect(variant,f'A{14+k} stuck {"high" if high else "low"}','Fail',(str(first),f'Bank {answer(first)}',f'A{14+k}',wrong),sum(answer(b)==b for b in range(8,n)),rebank(rom,answer))
 # A chip that holds less repeats from the start.
 for held in [h for h in (16,32,64,128,256) if h<n]:
  expect(variant,f'{held} banks held','Fail',(str(held),'Bank 0',f'A{14+held.bit_length()-1}',wrong),held-8,rebank(rom,lambda b:b%held))
 # Two banks swapped: the number is right for neither, and no single line explains it.
 swap={20:43,43:20};expect(variant,'two banks swapped','Fail',('20','Bank 43','-',wrong),n-10,rebank(rom,lambda b:swap.get(b,b)))
 # Open data lines, and a changed number at each edge of a middle bank and of the last one.
 blank=rom[:(n-1)*SIZE]+b'\xff'*SIZE;expect(variant,'last bank blank','Fail',(str(n-1),'No tag','-',wrong),n-9,blank)
 for bank in (8,n//2,n-1):
  for at in (0,0x2000,0x3ff8):expect(variant,f'bank {bank} edge {at:04x}','Fail',(str(bank),'No tag','-',wrong),n-9,changed(rom,bank*SIZE+at))
 # One bad byte between the edges is outside the numbers, and only All data reads it.
 bad=changed(rom,30*SIZE+0x1234);expect(variant,'one byte, numbers only','Pass',clean,n-8,bad)

def controls(variant):
 c=Large(variant)
 try:
  assert [c.field(k) for k in range(4)]==['Numbers','-','-','Not run'] and c.first()[3]=='None found yet',c.text()
  c.press('right');assert c.field(0)=='All data';c.press('left');assert c.field(0)=='Numbers';c.press('right')
  # B stops a read, keeps its counts, claims nothing, and does not also leave.
  c.press('a',after=80);assert c.field(3)=='Reading' and 'B: stop' in c.row(15),c.text()
  c.p.button_press('b');c.tick(8);c.p.button_release('b');c.tick(1);c.p.button_press('b');c.tick(8);c.p.button_release('b');c.tick(30)
  assert c.field(3)=='Stopped' and c.first()[3]=='None found yet',c.text()
  c.press('b');c.tick(60);assert '4 of 4' in c.row(17) and c.get('selected_test')==place(variant,'Big ROM'),c.text()
 finally:c.done()

def all_data(variant,cgb=True):
 """Every byte of every bank, then with one byte changed."""
 rom=ROMS[variant].read_bytes();n=BANKS[variant];limit=n*4
 expect(variant,'all data','Pass',('-','-','-','None wrong'),n-8,whole=True,cgb=cgb,limit=limit)
 expect(variant,'one byte','Fail',('30','Bad data','-','First wrong bank'),n-9,changed(rom,30*SIZE+0x1234),True,cgb,limit)

if __name__=='__main__':
 variant=sys.argv[1]
 if 'all' in sys.argv[2:]:all_data(variant);print(f'{variant}: every byte of {BANKS[variant]} banks, and one changed byte found')
 else:
  controls(variant);check(variant)
  print(f'{variant}: all banks and far jumps, each line stuck low and high, smaller chips, swapped, blank and damaged banks, stop and the way out passed')
