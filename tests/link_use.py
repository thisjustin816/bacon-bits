"""Link as two people use it: one end waiting, wrong settings, and leaving.

One console alone must name the console it waits for, and the return chord
must open the dialog over a running test and over a stopped one. On the
free-running cable of two_consoles.py, a wait before the first packet must
stay out of the run clock, the longest reply and the late count. Ends with
different tests must not be told only that a role is wrong. When the shared
state stops agreeing while packets still flow, the host must read Stalled
after ten minutes, not Pass. In SameBoy, the cable's squares must show whole
poses on every frame of a Busy game run. The serial interrupt must keep
GBDK's wait for a safe LCD mode, without which a tile write now and then
misses and leaves a wrong tile until the next redraw.
"""
from pathlib import Path
import argparse,collections,concurrent.futures,os,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cart import Cart,ROMS,symbols
from libretro import SameBoyPair
from link_pair import start,run_frames_paired

CHORD=('a','b','start','select')
ALL_LOAD,SHARED_STATE,BUDGET=4,3,120
WAIT=700

def alone(rom,_):
 for role,wanted in (('host','Waiting for peer'),('peer','Waiting for host')):
  cart=Cart(rom)
  try:
   cart.press('right');cart.press('a',after=60);cart.press('a',after=60)
   if role=='peer':cart.press('right')
   cart.press('start',after=60);assert wanted in cart.text(),(role,'waits for the wrong console',cart.text())
   for state in ('running','stopped'):
    assert cart.get('running')==(state=='running'),state
    cart.hold(CHORD,20);cart.tick(60)
    assert 'Test menu' in cart.text() and not cart.get('running'),('No dialog from the return chord',role,state,cart.text())
    cart.press('b',after=60);assert wanted in cart.text(),('Continue left the page',cart.text())
  finally:cart.close()

class Two:
 def __init__(self,rom,folder,**settings):self.pair,self.syms=start(rom,folder,**settings)
 def get(self,i,name,size=4):at=self.syms['_'+name];return int.from_bytes(bytes(self.pair.machines[i].memory[at:at+size]),'little')
 def row(self,i,y):return ''.join(chr(t+32) if t<96 else '#' for t in self.pair.machines[i].memory[0,0x9800+y*32:0x9814+y*32])
 def run(self,frames):run_frames_paired(self.pair,frames)

def late_start(rom,_):
 with tempfile.TemporaryDirectory() as d:
  two=Two(rom,d,test=SHARED_STATE)
  try:
   two.pair.cable.connected=False;two.run(WAIT)
   assert [two.get(i,'good') for i in range(2)]==[0,0] and 'Wait' in two.row(0,17),'A packet arrived with no cable'
   two.pair.cable.connected=True;two.run(400)
   for i in range(2):
    assert two.get(i,'good')>10 and not two.get(i,'first_code',1),('The link did not start',i)
    assert two.get(i,'elapsed_seconds')<=400//60+1,('The wait is on the run clock',i,two.get(i,'elapsed_seconds'))
   assert two.get(0,'updates')>=1 and two.get(0,'max_reply')<2*BUDGET,('The wait is in the longest reply',two.get(0,'max_reply'))
   assert two.get(0,'deadlines')<=two.get(0,'updates')+1,('The wait counted as late',two.get(0,'deadlines'))
  finally:two.pair.close()

def wrong_test(rom,_):
 def setup(index,press):
  if index:
   for key in ('up','up','up','right'):press(key)
 with tempfile.TemporaryDirectory() as d:
  two=Two(rom,d,test=ALL_LOAD,setup=setup)
  try:
   assert [two.get(i,'profile',1) for i in range(2)]==[ALL_LOAD,0],'Tests not set'
   two.run(260)
   for i in range(2):assert 'Role or test' in two.row(i,15) and 'Fail' in two.row(i,17),(i,two.row(i,15),two.row(i,17))
  finally:two.pair.close()

def stalled(rom,_):
 with tempfile.TemporaryDirectory() as d:
  two=Two(rom,d,test=SHARED_STATE,host_cpu=1,peer_cpu=1)
  try:
   two.run(150);at=two.syms['_simulation']+3;two.pair.machines[1].memory[at]^=1
   at=two.syms['_elapsed_seconds'];two.pair.machines[0].memory[at]=596&255;two.pair.machines[0].memory[at+1]=596>>8
   two.run(850)
   assert two.get(0,'elapsed_seconds')>=600 and not two.get(0,'first_code',1) and two.get(1,'state_errors'),'The case did not form'
   assert 'Stalled' in two.row(0,17),('Host verdict with no agreement',two.row(0,17))
  finally:two.pair.close()

def cable(rom,core):
 p=SameBoyPair(core,rom);p.tick(300)
 try:
  for i in range(2):
   p.tap(i,'right');p.tap(i,'a',60)
   for _ in range(3):p.tap(i,'down')
   p.tap(i,'a',60)
  p.tap(1,'right');p.tap(1,'start',30);p.tap(0,'start',300)
  seen=[collections.Counter(),collections.Counter()]
  for _ in range(1800):
   p.tick()
   for i in range(2):seen[i][p.screen(i).crop((0,48,160,64)).tobytes()]+=1
  assert [len(s) for s in seen]==[4,4],('The cable showed a broken pose, frames of each',[sorted(s.values()) for s in seen])
 finally:p.close()

def main():
 a=argparse.ArgumentParser();a.add_argument('--core',type=Path,required=True);a.add_argument('--rom',type=Path,default=ROMS['mbc5']);args=a.parse_args()
 failures=[]
 if '_nowait_int_handler' in symbols(args.rom):failures.append('An interrupt returns without waiting for a safe LCD mode')
 with concurrent.futures.ProcessPoolExecutor(min(4,os.cpu_count() or 1)) as pool:
  runs={case.__name__:pool.submit(case,args.rom,args.core) for case in (alone,late_start,wrong_test,stalled,cable)}
  for name,run in runs.items():
   try:run.result();print(name,'passed',flush=True)
   except AssertionError as error:failures.append((name,error.args))
 for failure in failures:print(failure)
 assert not failures,f'{len(failures)} failed'
 print('Link: waits stay out of the readings, each end names what it waits for, the return chord opens the dialog, a stalled state is not a Pass, and the cable draws whole')

if __name__=='__main__':main()
