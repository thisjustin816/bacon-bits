"""The 128 KB cartridge: sixteen banks apart, their edges, a power cycle, and cartridges that hold less."""
from pathlib import Path
from pyboy import PyBoy
from cart import ORDER,Cart,ROMS
from report import BANKS,Report,fill

def expected(a,bank):
 """The Address pattern and the sixteen tag bytes, as TESTING.md gives them."""
 return (0x39+bank*23+a*7)&255 if a<16 else (a^(a>>8)^bank)&255
def wait(c,limit=9000):
 for _ in range(limit//8):
  if 'SRAM result' in c.text():return c.tick(40)
  c.tick(8)
 raise AssertionError(c.text())
def bank(c,n):return bytes(c.p.memory[n,0xa000:0xbfff])+bytes([c.p.memory[n,0xbfff]])
def write(c):
 """The Bank check preset, confirmed."""
 c.go('SRAM');c.preset(2);assert c.get('ram_banks')==BANKS['sram128'] and c.get('ram_mode')==1
 c.press('a');c.press('down');c.press('a');wait(c)
def field(c,n):return c.row(6+2*n)[11:19].strip()

def whole():
 c=Report('sram128',fill(0x2000,16));write(c)
 assert field(c,0)=='Pass' and c.get('ram_checked',4)==16*8192-32,c.text()
 for n in range(16):
  size=8160 if not n else 8192;data=bank(c,n);want=bytes(expected(a,n) for a in range(size))
  assert data[:size]==want,(n,[a for a in range(size) if data[a]!=want[a]][:4])
 return c

def power_cycle():
 """The same battery file on a fresh console, then with one byte changed at each edge."""
 c=whole();folder=Path(c.folder.name);c.p.stop(save=True);ram=folder/'cart.gbc.ram';saved=ram.read_bytes();assert len(saved)==0x20000,len(saved)
 for at,want in ((None,None),(0x1ffff,('15','8191')),(0x1e000,('15','0')),(0x10000,('8','0')),(0xffff,('7','8191')),(0x1fdf,('0','8159'))):
  d=Cart(ROMS['sram128']);d.p.stop(save=False);path=Path(d.folder.name)/'cart.gbc'
  data=bytearray(saved)
  if at is not None:data[at]^=0x10
  (path.parent/'cart.gbc.ram').write_bytes(data)
  d.p=PyBoy(str(path),window='null',sound_emulated=False);d.p.set_emulation_speed(0);d.p.tick(240,True)
  d.go('SRAM');d.preset(1);d.press('a');wait(d)
  if at is None:assert field(d,0)=='Pass' and d.get('ram_checked',4)==0x20000-32,d.text()
  else:
   assert field(d,0)=='Fail' and field(d,1)=='1',(hex(at),d.text());d.press('select');assert (field(d,0),field(d,1))==want,(hex(at),d.text())
  d.close()
 c.folder.cleanup();c.folder_.cleanup()

def holds_less():
 """Banks that repeat must fail, and never pass, whatever the cartridge holds."""
 for held in (1,4,8):
  c=Report('sram128',[],held=held);write(c);assert field(c,0)=='Fail' and not c.get('ram_valid'),(held,c.text())
  c.press('select');first=(field(c,0),field(c,1));last=(16-held)&15
  # Bank 0 holds the tag of the last bank that landed on it.
  assert first==('0','0') and int(field(c,2))==0x39 and int(field(c,3))==(0x39+last*23)&255,(held,c.text())
  # The banks the cartridge does have pass on their own.
  c.press('b');c.press('down')
  while c.get('ram_banks')!=held:c.press('left')
  c.press('a');c.press('down');c.press('a');wait(c);assert field(c,0)=='Pass' and c.get('ram_checked',4)==held*8192-32,(held,c.text());c.done()

def no_motor():
 """Nothing on this cartridge offers or sets the motor bit."""
 c=Cart(ROMS['sram128']);names=[]
 for k in range(len(ORDER['sram128'])):
  assert c.get('selected_test')!=1 or 'Report' in c.text(),c.text()
  names.append(c.text());c.press('right')
 assert not any('Rumble' in text or 'Clock' in text for text in names) and c.get('selected_test')==0
 rom=ROMS['sram128'].read_bytes();assert rom[0x147]==0x1b and rom[0x149]==4
 c.close()

if __name__=='__main__':
 power_cycle();holds_less();no_motor()
 print('128 KB cartridge: sixteen separate banks, both edges of the first, middle and last, a power cycle, failures on 8, 32 and 64 KB, and no motor passed')
