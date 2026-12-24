"""When Link's slow replies happened, on two consoles with a faulty cable.

Uses the free-running cable of two_consoles.py with the Shared state test and
3-byte Custom bursts, where a healthy reply takes about 95 frames and is late
after 160. The suite keeps its own log
of the run: the clock the cartridge shows whenever a maximum moves or a reply
goes late, and the frames between accepted steps, counted here. Three unplugs
of different lengths, with the clock moved on before each, give each record
a different time. The recorded times, the count of replies over 75% of the
budget and the list of the last four must agree with that log, and the Timing
page must show them. While the cable is out for more than two seconds the
main page must keep this console's marker as a ring and take the other's
away, and it must show balls again once steps are accepted. At the end one
bit of the peer's shared state changes: the peer must show crosses, and the
host, which gets no further answer, rings once ten
seconds pass.
"""
from pathlib import Path
import re,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cart import ROMS
from link_pair import start,run_frames_paired
from link_stress import custom,IDLE_0US

SHARED_STATE,CUSTOM=3,3
BURST,NEAR=3,120
HOST,PEER=0,1
# Tiles from src/bb.h.
CROSS,BALL,RING=108,110,111
MAXIMA=('max_reply','max_gap','max_recovery')

def clock(seconds):return f'{seconds//60}:{seconds%60:02d}'

def main():
 rom=Path(sys.argv[1]) if len(sys.argv)>1 else ROMS['mbc5']
 with tempfile.TemporaryDirectory() as d:
  pair,syms=start(rom,d,test=SHARED_STATE,rate=CUSTOM,host_cpu=1,peer_cpu=1,setup=custom(burst=BURST,idle=IDLE_0US))
  missing=[n for n in ('max_reply_sec','max_gap_sec','max_recovery_sec','first_late_sec','near_replies') if '_'+n not in syms]
  assert not missing,('The ROM does not record these',missing)
  def get(i,name,size=4,index=0):at=syms['_'+name]+index*size;return int.from_bytes(bytes(pair.machines[i].memory[at:at+size]),'little')
  def rows(i):return [''.join(chr(t+32) if t<96 else '#' for t in pair.machines[i].memory[0,0x9800+y*32:0x9814+y*32]) for y in range(18)]
  def marks(i):
   """Tiles of the shown markers, this console's first; None for one off the screen."""
   at=syms['_shadow_OAM'];cells=bytes(pair.machines[i].memory[at:at+8])
   return tuple(cells[k+2] if cells[k] and cells[k+1] else None for k in (0,4))
  times=[{},{}];late=[];waits=[]
  last=[{n:get(i,n) for n in MAXIMA} for i in range(2)];state={'late':0,'steps':get(HOST,'updates'),'frame':0,'at':None,'clock':[0,0]}
  def run(frames):
   for _ in range(frames):
    run_frames_paired(pair,1);state['frame']+=1
    for i in range(2):
     now=get(i,'elapsed_seconds')
     # The clock may tick in the frame that sets a record, so either second is right.
     for name in MAXIMA:
      value=get(i,name)
      if value!=last[i][name]:last[i][name]=value;times[i][name]=(state['clock'][i],now)
     if i==HOST:
      if get(i,'deadlines')!=state['late']:state['late']+=1;late.append((state['clock'][i],now))
      steps=get(i,'updates')
      if steps!=state['steps']:
       if state['at'] is not None:waits.append((state['frame']-state['at'],now))
       state['steps']=steps;state['at']=state['frame']
     state['clock'][i]=now
  def set_clock(seconds):
   for i in range(2):
    at=syms['_elapsed_seconds']
    for k,b in enumerate(seconds.to_bytes(4,'little')):pair.machines[i].memory[at+k]=b
    state['clock'][i]=seconds
  def unplug(frames,seconds):
   set_clock(seconds);pair.cable.connected=False;run(frames);shown=[marks(i) for i in range(2)];pair.cable.connected=True;run(220);return shown
  try:
   run(150);healthy=[marks(i) for i in range(2)]
   unplug(40,983);early=len(late)
   lost=unplug(170,3605);first_late=late[0] if late else None
   recovered=[marks(i) for i in range(2)]
   unplug(90,6000)
   recorded=[{n:get(i,n+'_sec') for n in MAXIMA} for i in range(2)]
   near=get(HOST,'near_replies');at=get(HOST,'near_next',1)
   kept=[(get(HOST,'near_frames',2,(at-1-k)%4),get(HOST,'near_sec',4,(at-1-k)%4)) for k in range(min(4,near))]
   late_sec=get(HOST,'first_late_sec');deadlines=get(HOST,'deadlines');fail=get(HOST,'first_sec')
   # The timing page: right twice, then A through its five views.
   for _ in range(2):pair.press(HOST,'right');run_frames_paired(pair,30)
   pages=[]
   for _ in range(5):pages.append(rows(HOST));pair.press(HOST,'a');run_frames_paired(pair,30)
   shown=dict(near=get(HOST,'near_replies'),late=get(HOST,'deadlines'),gap=get(HOST,'max_gap'))
   pair.press(HOST,'right');run_frames_paired(pair,60);back=marks(HOST)
   # One bit of the peer's ball position, three bytes into its state.
   pair.machines[PEER].memory[syms['_simulation']+3]^=1
   # The host still counts the last step as live until ten seconds pass without another.
   run_frames_paired(pair,200);waiting=marks(HOST);run_frames_paired(pair,450)
   mismatch=[marks(i) for i in range(2)];errors=get(PEER,'state_errors')
  finally:pair.close()
 print('times',times,'late',late,'recorded',recorded,'late_sec',late_sec);print('waits',waits,'late after the short unplug',early);print('near',near,kept)
 print('marks',healthy,lost,recovered,back,mismatch)
 for page in pages:print('\n'.join(page[4:18]))
 for i in range(2):
  for name in MAXIMA:
   if i==PEER and name=='max_reply':assert name not in times[i];continue
   assert recorded[i][name] in times[i][name],('Record time differs from the log',i,name,recorded[i],times[i])
 # The short unplug makes a long reply that is still on time, and the last one is late after the first.
 assert not early and first_late and late_sec in first_late and 3605<=late_sec<6000,('First late reply',early,late_sec,first_late)
 assert deadlines==len(late)>=2,(deadlines,late)
 long=[w for w in waits if w[0]>NEAR+2];unsure=[w for w in waits if abs(w[0]-NEAR)<=2]
 assert len(long)>=2 and len(long)<=near<=len(long)+len(unsure),('Replies over 75% of the budget',near,waits)
 listed=[w for w in waits if w[0]>=NEAR-2]
 for frames,seconds in kept:
  assert any(abs(frames-w)<=2 and s-1<=seconds<=s for w,s in listed),('Listed reply not in the log',frames,seconds,listed)
 assert [s for _,s in kept]==sorted((s for _,s in kept),reverse=True),('List is not newest first',kept)
 field=lambda page,row:(page[6+2*row][2:11].strip(),page[6+2*row][11:19].strip())
 # A maximum may move between reading memory and the page, except the ones only a longer unplug moves.
 assert [field(pages[1],r) for r in range(4)]==[('Reply at',clock(recorded[HOST]['max_reply'])),('Gap at',clock(recorded[HOST]['max_gap'])),('Recov at',clock(recorded[HOST]['max_recovery'])),('Fail at',clock(fail))],pages[1]
 assert field(pages[2],2)==('Late at',clock(late_sec)) and field(pages[2],0)[0]=='Over 75%' and near<=int(field(pages[2],0)[1])<=shown['near'] and field(pages[2],1)==('Late',str(shown['late'])),pages[2]
 lines=[field(pages[3],r) for r in range(len(kept))]
 assert all(re.fullmatch(r'\d+:\d\d',a) and re.fullmatch(r'\d+ fr',b) for a,b in lines) and (clock(kept[0][1]),f'{kept[0][0]} fr') in lines,(lines,kept)
 assert 'Wire b/s' in pages[4][8] and 'Budget' in pages[0][12],(pages[0],pages[4])
 assert healthy==[(BALL,BALL)]*2 and recovered==healthy and back==(BALL,BALL),(healthy,recovered,back)
 assert lost==[(RING,None)]*2,('Markers while no packets come',lost)
 assert errors>=1 and waiting==(BALL,BALL) and mismatch==[(RING,RING),(CROSS,CROSS)],('Markers after a state mismatch',errors,mismatch)
 print('Link: the times of the longest reply, gap, recovery and first late reply, and the replies over 75% of the budget, match a log kept outside the cartridge; '
       'markers turn to a lone ring without packets, crosses on a mismatch and rings while a step is overdue')

if __name__=='__main__':main()
