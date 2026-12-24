"""Link's packets leave in order when the serial interrupt lands inside refill.

The interrupt frees a slot and moves on to the next packet at any point in the
main loop, so refill can meet a queue that changes while it picks a slot. The
cable suites reach that few-cycle window too rarely to depend on. Here a hook
makes the interrupt's change at each instruction of refill before the packet
is built, on each pass through it, and the queue must still hold consecutive
packet numbers from the one being sent.
"""
import re
from cart import Cart,ROMS,ROOT

SLOTS,PACKET=8,16

def points(rom_symbols):
 """The address of each instruction in refill up to its call of make_packet."""
 listing=(ROOT/'build/objects/build_adapted_link.c.lst').read_text()
 body=re.search(r'_refill::\n(.*?call\t_make_packet)',listing,re.S).group(1)
 start=int(re.search(r'([0-9A-F]{8})\s+\d+ _refill::',listing).group(1),16)
 base=rom_symbols['_refill']
 return [base+int(m.group(1),16)-start for m in re.finditer(r'^\s+([0-9A-F]{8}) [0-9A-F]{2}.*?\[',body,re.M)]

class Queue:
 def __init__(self,cart):self.m=cart.p.memory;self.at={n:cart.syms['_'+n]&0xffff for n in ('active','ready','tx','running')}
 def ready(self,ahead):return self.m[self.at['ready']+(self.m[self.at['active']]+ahead)%SLOTS]
 def advance(self):
  """What serial_isr does after a packet's last byte."""
  active=self.m[self.at['active']];self.m[self.at['ready']+active]=0;self.m[self.at['active']]=(active+1)%SLOTS
 def numbers(self):
  """The packet numbers waiting, from the one being sent up to the first free slot."""
  found=[]
  for ahead in range(SLOTS):
   if not self.ready(ahead):break
   at=self.at['tx']+PACKET*((self.m[self.at['active']]+ahead)%SLOTS);found.append(int.from_bytes(bytes(self.m[at+3:at+7]),'little'))
  return found

def main():
 cart=Cart(ROMS['mbc5']);fired=0
 try:
  cart.press('right');cart.press('a',after=60);cart.press('a',after=60);cart.press('start')
  queue=Queue(cart);assert queue.m[queue.at['running']]==1,'The test did not start'
  bank=cart.syms['_refill']>>16;entry=cart.syms['_refill']&0xffff
  where=points(cart.syms);assert len(where)>5,('refill not found in the listing',where)
  for address in where:
   for visit in range(1,SLOTS):
    state={'visits':0,'fired':0}
    def reached(_):
     if (address&0xffff)==entry:state['visits']=0
     state['visits']+=1
     # One free slot, the last, as when the main loop is just behind the wire.
     if state['visits']==visit and state['fired']<3 and all(queue.ready(i) for i in range(1,SLOTS-1)) and not queue.ready(SLOTS-1):
      queue.advance();state['fired']+=1
    def entered(_):state['visits']=0
    if (address&0xffff)!=entry:cart.p.hook_register(bank,entry,entered,None)
    cart.p.hook_register(bank,address&0xffff,reached,None)
    for _ in range(40):
     cart.tick();numbers=queue.numbers()
     assert numbers==list(range(numbers[0],numbers[0]+len(numbers))),('Packets out of order',f'refill+{(address&0xffff)-entry}, pass {visit}',numbers)
    cart.p.hook_deregister(bank,address&0xffff)
    if (address&0xffff)!=entry:cart.p.hook_deregister(bank,entry)
    fired+=state['fired']
    if not state['fired']:break
  assert fired>=len(where),('The change was made too rarely to judge',fired,len(where))
 finally:cart.close()
 print(f'Packets stay in order with the queue moved on at {len(where)} instructions of refill, {fired} times')

if __name__=='__main__':main()
