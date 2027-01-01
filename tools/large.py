"""Fill the banks past the program with numbered test data, and fix the header's checksum.

Every bank holds its number and the number's complement at offsets 0, $2000 and
$3FF8, noise that differs in every bank, and a CRC that brings the checksum of
the whole bank to zero. Nothing here comes from another ROM."""
from pathlib import Path
import binascii,os
ROOT=Path(__file__).resolve().parents[1]
EDGES=(0,0x2000,0x3ff8)
def bank_data(bank):
 data=bytearray();x=(bank*0x9e3779b1+1)&0xffffffff
 while len(data)<0x4000:
  x^=(x<<13)&0xffffffff;x^=x>>17;x^=(x<<5)&0xffffffff;data+=x.to_bytes(4,'little')
 for at in EDGES:data[at:at+4]=bank.to_bytes(2,'little')+(bank^0xffff).to_bytes(2,'little')
 data[0x3ffe:]=binascii.crc_hqx(bytes(data[:0x3ffe]),0xffff).to_bytes(2,'big')
 return bytes(data)
def fill(rom):
 rom=bytearray(rom)
 for bank in range(8,len(rom)//0x4000):rom[bank*0x4000:(bank+1)*0x4000]=bank_data(bank)
 rom[0x14e:0x150]=((sum(rom)-rom[0x14e]-rom[0x14f])&0xffff).to_bytes(2,'big')
 return bytes(rom)
if __name__=='__main__':
 path=ROOT/os.environ.get('BB_BUILD_DIR','build')/'bacon-bits.gbc'
 rom=fill(path.read_bytes());path.write_bytes(rom);print(f'Filled banks 8 to {len(rom)//0x4000-1}')
