"""The markers on Link's two drawn Game Boys, on two consoles in SameBoy.

Both markers on both screens must stand where the last step the consoles
agreed on puts them. The expected place comes from the count of accepted
steps, worked out here apart from the cartridge, and the markers are read
from the pixels of every frame. Each case gives the host's role to a
different console and switches the test on late on one of them. Until a step
is accepted the drawn screens must be empty, so an unanswered console never
looks in sync. The consoles must pass through the same steps in the same
order, the host no more than one behind while its answer travels. After a
stop the markers become rings where they stood. Packets only has no shared
state, so its screens stay empty while packets flow.
"""
from pathlib import Path
import argparse,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cart import ROMS,symbols,variant_of,place as card
from libretro import SameBoyPair

# The inside of each drawn screen: left edge of this console's and the other's, then top and size.
LEFT,RIGHT,TOP,WIDTH,HEIGHT=21,123,68,15,10
BALL=('.##.','####','####','.##.')
RING=('.##.','#..#','#..#','.##.')
SHAPES={'ball':BALL,'ring':RING}

def place(step):
 """Two pixels a step across six columns and four rows, turning at each edge."""
 x,y=step%10,step%6
 return 2*(10-x if x>5 else x),2*(6-y if y>3 else y)

def inside(image,left):
 """The drawn screen's dark pixels, as a set of points. Its corner is always paper."""
 cells=image.crop((left,TOP,left+WIDTH,TOP+HEIGHT)).convert('L').tobytes()
 return {(i%WIDTH,i//WIDTH) for i,level in enumerate(cells) if level!=cells[-1]}

def shape(points):
 """The marker's name and place, None for an empty screen."""
 if not points:return None
 x0,y0=min(x for x,_ in points),min(y for _,y in points)
 for name,rows in SHAPES.items():
  if points=={(x0+x,y0+y) for y,row in enumerate(rows) for x,cell in enumerate(row) if cell=='#'}:return name,x0,y0
 raise AssertionError(('Unknown marker',sorted(points)))

class Link:
 def __init__(self,core,rom,model,host,preset=1):
  self.syms=symbols(rom);self.host=host;self.p=SameBoyPair(core,rom,model);self.p.tick(300)
  for console in range(2):
   for _ in range(card(variant_of(rom),'Link')):self.p.tap(console,'right')
   self.p.tap(console,'a',after=60)
   for _ in range(preset-1):self.p.tap(console,'down')
   self.p.tap(console,'a',after=60)
   if console!=host:self.p.tap(console,'right')
  got=[self.get(ram,'host') for ram in self.p.ram()]
  assert got==[int(i==host) for i in range(2)],('Roles not set',got)
 def get(self,ram,name,size=1):at=self.syms['_'+name]-0xc000;return int.from_bytes(ram[at:at+size],'little')
 def steps(self,ram):return self.get(ram,'updates',4)+self.get(ram,'barriers',4)
 def marks(self,console):
  image=self.p.screen(console);return shape(inside(image,LEFT)),shape(inside(image,RIGHT))
 def close(self):self.p.close()

def moved(link,frames):
 """Each console's places in order, checked against its accepted steps on every frame."""
 seen=[[],[]]
 for _ in range(frames):
  link.p.tick();now=[link.steps(ram) for ram in link.p.ram()]
  assert 0<=now[1-link.host]-now[link.host]<=1,('Host and peer steps apart',now)
  for console in range(2):
   left,right=link.marks(console)
   assert left==right,('The two drawn screens differ',console,left,right)
   if left is None:
    assert now[console]<=1,('No marker after steps were agreed',console,now)
    continue
   assert left[0]=='ball',('Running, but not a ball',left)
   seen[console].append((left[1:],now[console]))
 # A frame shows the step accepted a few frames earlier at most, never a later one.
 lag=0
 for places in seen:
  behind=0
  for at,step in places:
   if at==place(step):behind=0;continue
   behind+=1;lag=max(lag,behind)
   assert at==place(step-1),('Marker away from the last agreed steps',at,step,place(step),place(step-1))
 assert lag<=8,('Marker behind the agreed step for frames',lag)
 return [list(dict.fromkeys((step,at) for at,step in places if at==place(step))) for places in seen],lag

def main():
 a=argparse.ArgumentParser();a.add_argument('--core',type=Path,required=True);a.add_argument('--rom',type=Path,default=ROMS['mbc5']);args=a.parse_args()
 for model in ('Game Boy Color','Game Boy'):
  for host,late in ((0,0),(0,1),(1,0),(1,1)):
   link=Link(args.core,args.rom,model,host)
   try:
    link.p.tap(1-late,'start',after=200)
    assert link.marks(1-late)==(None,None),('A console alone shows a marker',model,link.marks(1-late))
    link.p.tap(late,'start',after=0)
    paths,lag=moved(link,1500)
    assert min(map(len,paths))>=8,('Too few steps to judge',[len(path) for path in paths])
    common=min(len(path) for path in paths)
    assert paths[0][:common]==paths[1][:common],('The consoles took different paths',paths)
    assert all(link.get(ram,'first_code')==0 for ram in link.p.ram()),'The clean run recorded a failure'
    # The first B holds the screen and the second stops. The host stops first: a host whose peer stops mid-packet reads a broken one.
    for console in (host,1-host):
     for _ in range(2):link.p.tap(console,'b',after=30)
    rams=link.p.ram()
    for console in range(2):
     want=('ring',*place(link.steps(rams[console])))
     assert link.marks(console)==(want,want),('Stopped markers are not rings in place',console,link.marks(console),want)
    print(f'{model}, console {host+1} hosts, console {late+1} late: {common} steps matched, at most {lag} frames behind',flush=True)
   finally:link.close()
 link=Link(args.core,args.rom,'Game Boy Color',0,preset=2)
 try:
  link.p.tap(1,'start');link.p.tap(0,'start',after=600)
  assert all(link.get(ram,'good',4)>10 for ram in link.p.ram()),'Packets only never ran'
  assert [link.marks(i) for i in range(2)]==[(None,None)]*2,'Packets only shows a shared step'
 finally:link.close()
 print('Both drawn Game Boys on both consoles follow the same agreed steps; screens are empty before one and under Packets only, and rings after a stop')

if __name__=='__main__':main()
