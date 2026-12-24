"""Link's rate presets, Custom pacing and masked workload over a free-running cable.

Uses the cable of two_consoles.py, where an edge that finds the peer
unarmed is lost. Each case runs both benches for 420 frames and reads the
counters and the bytes each end took, at normal and at double speed.

The Paced, Burst and Full presets, on either wire, must stay clean and move
the bytes in BASELINE: Paced and Burst within 1%, Full within 3%, so a redraw
that takes time from the traffic, or a change in pacing, fails. All load, the
power-on test, must move at least the bytes it moved in v1.3.0, whose default
page was cheaper to draw than the traffic page then was. The host must clock the wire at the period the Link setting
names, since the loop's work, not the wire, limits Full on either one, and
each end must hold the Burst, Idle and masked-lines steps the case set. Custom bursts of 8 bytes
with 488 us between them must stay clean and move at least 1.2 times the
Burst preset's bytes; the loop's own work, not the burst, limits both.
That work also spaces bytes about 6 ms apart even with no idle, so a mask
breaks the link only when it outlasts that gap. With 8 lines masked each
frame on both ends, as the Busy game preset sets, Burst must stay clean.
Custom All with no idle and 64 lines (7.3 ms) masked on the peer loses the
bytes that arrive while the peer's interrupts are off and fails.
64 masked lines on the host must stay clean and only slow it, as the host
sends nothing while its own interrupts are off.
"""
from pathlib import Path
import concurrent.futures,os,sys,tempfile,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cart import ROMS
from link_pair import start,counters,run_frames_paired,clean_ok
from two_consoles import pyboy_module

# Rows on the second setup page, in the order setup() steps through them.
BURST_DEFAULT,IDLE_DEFAULT=4,6
IDLE_0US,IDLE_488US=0,4
MASKED_8,MASKED_64=4,7
# Peer bytes in 420 frames under Sustain, by CPU speed.
BASELINE={0:{'Paced':371,'Burst':703,'Full':985,'Full on the fast wire':985},
          1:{'Paced':410,'Burst':1276,'Full':1568,'Full on the fast wire':1568}}
# Peer bytes in 420 frames under All load in v1.3.0, by CPU speed.
FLOOR={0:{'All load, Burst':700,'All load, Full':855},1:{'All load, Burst':1264,'All load, Full':1405}}
TOLERANCE={'Paced':0.01,'Burst':0.01,'Full':0.03,'Full on the fast wire':0.03}

def custom(burst=None,idle=None,masked=(0,0)):
 """A setup() for start() that sets Burst and Idle on the host and the
 masked-lines step on each end. The cursor starts on the CPU row."""
 def setup(index,press):
  press('down')
  if index==0 and burst is not None:
   for _ in range((burst-BURST_DEFAULT)%17):press('right')
  press('down')
  if index==0 and idle is not None:
   for _ in range((idle-IDLE_DEFAULT)%8):press('right')
  press('down')
  for _ in range(masked[index]):press('right')
 # What each end must hold afterwards: masked lines on both, Burst and Idle on the host.
 setup.want=[{'masked_step':masked[0],'burst_len':burst,'idle_step':idle},{'masked_step':masked[1]}]
 return setup

def measure(rom,**settings):
 """Counters, edges lost and bytes taken by each end, the edge periods each
 end clocked the wire at, and the steps each end held that the case set."""
 want=getattr(settings.get('setup'),'want',[{'masked_step':0},{'masked_step':0}])
 with tempfile.TemporaryDirectory() as d:
  pair,syms=start(rom,d,**settings)
  try:
   held=[{name:pb.memory[syms['_'+name]] for name,value in w.items() if value is not None} for pb,w in zip(pair.machines,want)]
   expected=[{name:value for name,value in w.items() if value is not None} for w in want]
   run_frames_paired(pair,420)
   periods=[sorted(pb.mb.serial.clock_periods) for pb in pair.machines]
   return counters(pair,syms),list(pair.cable.missed),list(pair.cable.bytes),periods,(held,expected)
  finally:pair.close()

def failed(side):
 return any(side[name] for name in ('crc_errors','seq_errors','data_errors','timeouts','first_code'))

ALL_LOAD=4
# Each case: label, settings, whether it must fail, and a case whose peer
# byte count this one's must exceed by a factor (above 1) or stay under.
CASES=(
 ('Paced',dict(rate=0),False,None),
 ('Burst',dict(rate=1),False,None),
 ('Full',dict(rate=2),False,None),
 ('Full on the fast wire',dict(rate=2,link=1),False,None),
 ('Custom 8 bytes, 488 us idle',dict(rate=3,setup=custom(burst=8,idle=IDLE_488US)),False,('Burst',1.2)),
 ('Burst, 8 lines masked',dict(rate=1,setup=custom(masked=(MASKED_8,MASKED_8))),False,None),
 ('Custom All, no idle, peer masks 64 lines',dict(rate=3,setup=custom(burst=0,idle=IDLE_0US,masked=(0,MASKED_64))),True,None),
 ('Full, host masks 64 lines',dict(rate=2,setup=custom(masked=(MASKED_64,0))),False,('Full',0.9)),
 ('All load, Burst',dict(test=ALL_LOAD,rate=1),False,None),
 ('All load, Full',dict(test=ALL_LOAD,rate=2),False,None),
)

def run_case(rom,cpu,index):
 label,settings,_,_=CASES[index];started=time.monotonic()
 result=measure(rom,host_cpu=cpu,peer_cpu=cpu,**settings)
 sides,missed,taken,periods,(held,_)=result
 print(f'{cpu+1}x {label}: host {sides[0]}, peer {sides[1]}, edges lost {missed}, bytes taken {taken}, '
       f'clock periods {periods}, steps {held}; {time.monotonic()-started:.0f} s',flush=True)
 return result

def main():
 rom=Path(sys.argv[1]) if len(sys.argv)>1 else ROMS['mbc5']
 failures=[]
 # The cases don't depend on each other, so they share the processors. The harness's emulator copy is made first.
 pyboy_module()
 with concurrent.futures.ProcessPoolExecutor(min(4,os.cpu_count() or 1)) as pool:
  runs={(cpu,index):pool.submit(run_case,rom,cpu,index) for cpu in (0,1) for index in range(len(CASES))}
  measured={key:run.result() for key,run in runs.items()}
 for cpu in (0,1):
  results={}
  for index,(label,settings,fails,compare) in enumerate(CASES):
   sides,missed,taken,periods,(held,expected)=measured[cpu,index]
   results[label]=taken[1]
   if fails:ok=any(missed) and any(failed(side) for side in sides)
   else:ok=all(clean_ok(side) for side in sides) and not any(missed)
   # Only the host clocks: 512 cycles a bit, or 16 on the fast wire, halved at double speed.
   wire=(16 if settings.get('link') else 512)/(2 if cpu else 1)
   ok=ok and periods==[[wire],[]] and held==expected
   if label in BASELINE[cpu]:
    base=BASELINE[cpu][label];ok=ok and abs(taken[1]-base)<=TOLERANCE[label]*base
   if label in FLOOR[cpu]:ok=ok and taken[1]>=FLOOR[cpu][label]
   if compare:
    other,factor=compare;bound=factor*results[other]
    ok=ok and (taken[1]>=bound if factor>1 else taken[1]<bound)
   if not ok:failures.append((cpu,label,sides,missed,taken,periods,held,expected))
 assert not failures,failures
 print('Link stress: the presets keep their pace and stay clean, All load moves no less than in v1.3.0, an 8-byte Custom burst moves more than Burst, '
       '8 masked lines stay clean at Burst, 64 on the peer fail with no idle, and masked lines on the host only slow it, at both CPU speeds')

if __name__=='__main__':main()
