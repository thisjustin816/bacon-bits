"""Draw original native-size instruments and menu cards."""
from pathlib import Path
from generated import write_generated
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
# Scenes 0 and 5-7 are the four browser pages. The third card differs by
# release, and where it is Report the last page does without that card. A large
# release has one card more.
SCENES=8
RELEASES=[('mbc3_large','#if defined(BB_MBC3) && defined(BB_LARGE)'),('mbc3','#elif defined(BB_MBC3)'),('sram128','#elif defined(BB_SRAM128)'),('mbc5_large','#elif defined(BB_LARGE)'),('mbc5','#else')]
PER_RELEASE=(0,7)
def canvas():
 im=Image.new('P',(160,144),0);return im,ImageDraw.Draw(im)
def chip(d,x,y):
 for i in range(4):
  d.rectangle((x-3,y+2+i*5,x+23,y+3+i*5),fill=3);d.rectangle((x+2+i*5,y-3,x+3+i*5,y+23),fill=3)
 d.rectangle((x,y,x+20,y+20),fill=3);d.rectangle((x+2,y+2,x+18,y+18),fill=1)
 d.rectangle((x+5,y+5,x+15,y+15),fill=3);d.rectangle((x+8,y+8,x+12,y+12),fill=0)
def handheld(d,x,y):
 d.rectangle((x+2,y,x+24,y+37),fill=3);d.rectangle((x,y+2,x+26,y+34),fill=3)
 d.rectangle((x+2,y+2,x+24,y+33),fill=1);d.rectangle((x+4,y+4,x+22,y+17),fill=3)
 d.rectangle((x+6,y+6,x+20,y+15),fill=0)
 d.rectangle((x+5,y+25,x+13,y+27),fill=3);d.rectangle((x+8,y+22,x+10,y+30),fill=3)
 d.rectangle((x+18,y+25,x+20,y+27),fill=2);d.rectangle((x+22,y+22,x+24,y+24),fill=2)
def motor(d,x,y,phase):
 d.rectangle((x,y+6,x+26,y+23),fill=3);d.rectangle((x+2,y+8,x+24,y+21),fill=1)
 for j in range(3):d.line((x+7+j*6,y+9,x+7+j*6,y+20),fill=3)
 d.rectangle((x+27,y+12,x+35,y+15),fill=3);d.rectangle((x+32,y+(3 if phase%2 else 12),x+38,y+(13 if phase%2 else 22)),fill=2)
def panel(d,x,y):
 d.rectangle((x+2,y+2,x+74,y+44),fill=3);d.rectangle((x,y,x+73,y+43),fill=3);d.rectangle((x+1,y+1,x+72,y+42),fill=0)
 for p in [(x,y),(x+73,y),(x,y+43),(x+73,y+43)]:d.point(p,fill=0)
def clock(d,x,y,phase):
 d.ellipse((x,y,x+25,y+25),fill=3);d.ellipse((x+2,y+2,x+23,y+23),fill=1)
 d.line((x+12,y+5,x+12,y+13),fill=3,width=2)
 end=[(x+19,y+13),(x+12,y+20),(x+5,y+13),(x+12,y+5)][phase&3]
 d.line((x+12,y+13,*end),fill=2,width=2)
def tracks(d,x,y,phase):
 # Slowdown: the VBlank marker steps every pose, the Update marker every
 # other pose, as a game falls behind its frames.
 for row,step in ((y+11,phase),(y+25,phase//2)):
  d.line((x+12,row,x+61,row),fill=3)
  d.rectangle((x+13+step*12,row-3,x+18+step*12,row+3),fill=2)
def pocket(d,x,y):
 # A 16 x 24 handheld for the Link card.
 d.rectangle((x+1,y,x+14,y+23),fill=3);d.rectangle((x,y+1,x+15,y+22),fill=3)
 d.rectangle((x+2,y+2,x+13,y+21),fill=1);d.rectangle((x+3,y+3,x+12,y+11),fill=3);d.rectangle((x+5,y+5,x+10,y+9),fill=0)
 d.rectangle((x+3,y+16,x+7,y+17),fill=3);d.rectangle((x+4,y+15,x+6,y+18),fill=3);d.rectangle((x+10,y+15,x+12,y+17),fill=2)
def memory(d,x,y,phase):
 # A memory chip: legs on its long sides only, a notch, and a grid of cells.
 for i in range(6):
  for yy in (y,y+20):d.rectangle((x+4+i*7,yy,x+6+i*7,yy+3),fill=3)
 d.rectangle((x,y+4,x+45,y+19),fill=3);d.rectangle((x+2,y+6,x+43,y+17),fill=1)
 d.rectangle((x+2,y+10,x+4,y+13),fill=3)
 for i in range(4):d.rectangle((x+9+i*8,y+8,x+14+i*8,y+15),fill=2 if i==phase&3 else 3)
def flame(d,x,y,phase):
 # Burn In: a flame whose tip and core sway between two poses.
 rows=[(11,13),(10,13),(9,14),(9,15),(8,16),(7,17),(6,17),(5,18),(4,18),(3,19),(2,20),(2,21),(1,21),(1,22),(0,22),(0,22),(0,22),(0,22),(0,22),(1,21),(1,21),(2,20),(3,19),(5,17)]
 if phase&1:rows=[(22-b,22-a) if i<8 else (a,b) for i,(a,b) in enumerate(rows)]
 for i,(a,b) in enumerate(rows):d.line((x+a,y+i,x+b,y+i),fill=3)
 for i,(a,b) in enumerate(rows):
  if 3<=i<=21:d.line((x+a+2,y+i,x+b-2,y+i),fill=2)
 core=[(11,11),(10,12),(9,13),(8,13),(8,14),(7,15),(7,15),(7,15),(8,14),(9,13)]
 for i,(a,b) in enumerate(core):
  j=i+(1 if phase&1 else 0);d.line((x+a,y+11+j,x+b,y+11+j),fill=1)
def beam(d,x,y,phase):
 # Infrared: the two sensors from the instrument's own page, one sending arcs to the other.
 for xx in (x,x+37):
  d.rectangle((xx,y+4,xx+8,y+18),fill=3);d.ellipse((xx,y,xx+8,y+8),fill=3);d.rectangle((xx+3,y+5,xx+5,y+14),fill=1)
  d.line((xx+2,y+19,xx+2,y+24),fill=3);d.line((xx+6,y+19,xx+6,y+22),fill=3)
 for i in range(3):
  r=6+i*4;cx=x+9+i*3
  d.arc((cx-r+3,y+10-r,cx+r+3,y+10+r),-42,42,fill=3 if i==phase%4 else 2,width=2)
def cartridge(d,x,y,phase):
 # Cart report: a cartridge whose label is a list, read one line at a time.
 d.rectangle((x,y,x+25,y+23),fill=3);d.rectangle((x+2,y+2,x+23,y+21),fill=1);d.point((x+25,y),fill=0)
 for i in range(3):d.line((x+6+i*5,y+3,x+9+i*5,y+3),fill=3)
 d.rectangle((x+4,y+6,x+21,y+19),fill=3);d.rectangle((x+5,y+7,x+20,y+18),fill=0)
 for i in range(3):d.rectangle((x+7,y+9+i*3,x+18-i*2,y+10+i*3),fill=2 if i==phase else 3)
def banks(d,x,y,phase):
 # Big ROM: a stack of banks, read by an arrow that jumps between far ones.
 for i in range(6):d.rectangle((x+12,y+i*4,x+37,y+2+i*4),fill=3)
 at=(0,4,1,5)[phase]*4+y+1
 d.rectangle((x+14,at,x+35,at),fill=2)
 for i in range(4):d.line((x+6+i,at-3+i,x+6+i,at+3-i),fill=2)
 d.line((x,at,x+5,at),fill=2)
def picture(scene,phase,release='mbc5'):
 im,d=canvas()
 if scene==7:
  panel(d,4,37);tracks(d,4,37,phase)
  if release!='sram128':panel(d,82,37);cartridge(d,82+24,37+5,phase)
  if release.endswith('large'):panel(d,4,85);banks(d,4+18,85+6,phase)
 elif scene in [0,5,6]:
  for i,(x,y) in enumerate([(4,37),(82,37),(4,85),(82,85)]):
   panel(d,x,y)
   if scene==5:
    if i==0:
     # D-pad at the left, A above and right of B, like the console.
     d.rectangle((x+16,y+5,x+23,y+28),fill=3);d.rectangle((x+8,y+13,x+31,y+20),fill=3)
     for bx,by in ((x+52,y+6),(x+40,y+15)):d.ellipse((bx,by,bx+11,by+11),fill=3);d.ellipse((bx+2,by+2,bx+9,by+9),fill=2)
    elif i==1:
     d.rectangle((x+17,y+5,x+56,y+27),fill=3);d.rectangle((x+20,y+8,x+53,y+24),fill=1)
     for yy in range(y+8,y+24,4):
      for xx in range(x+20,x+53,4):
       if ((xx-x)//4+(yy-y)//4)&1:d.rectangle((xx,yy,min(xx+2,x+53),yy+2),fill=0)
    elif i==2:memory(d,x+14,y+5,phase)
    else:flame(d,x+25,y+5,phase)
   elif scene==6:
    if i==0:
     d.ellipse((x+26,y+4,x+45,y+23),fill=3);d.ellipse((x+29,y+7,x+42,y+20),fill=2 if phase&1 else 1);d.line((x+32,y+11,x+32,y+14),fill=0,width=2);d.line((x+31,y+23,x+31,y+29),fill=3);d.line((x+40,y+23,x+40,y+29),fill=3)
    elif i==1:
     beam(d,x+14,y+5,phase)
    elif i==3:
     # A printer with a printed strip out of its slot; its lamp blinks.
     d.rectangle((x+28,y+5,x+45,y+14),fill=0);d.rectangle((x+28,y+5,x+28,y+14),fill=1);d.rectangle((x+45,y+5,x+45,y+14),fill=1)
     for yy in range(y+7,y+13,3):d.line((x+31,yy,x+42,yy),fill=2)
     d.rectangle((x+20,y+14,x+53,y+27),fill=3);d.rectangle((x+22,y+16,x+51,y+18),fill=1);d.rectangle((x+46,y+21,x+49,y+23),fill=2 if phase&1 else 1)
    else:
     d.rectangle((x+22,y+6,x+49,y+25),fill=3);d.rectangle((x+24,y+8,x+47,y+23),fill=0)
     for yy in range(y+9,y+23,2):
      for xx in range(x+25,x+47,2):
       if ((xx-x)//2+(yy-y)//2+(phase&1))&1:d.rectangle((xx,yy,xx+1,yy+1),fill=1)
     d.rectangle((x+32,y+12,x+39,y+19),fill=2)
   elif i==0:chip(d,x+26,y+7)
   elif i==1:
    # Two handhelds joined at the top, a byte moving along the cable.
    pocket(d,x+6,y+6);pocket(d,x+54,y+6)
    d.line((x+22,y+11,x+53,y+11),fill=3,width=2)
    d.rectangle((x+26+phase*8,y+9,x+29+phase*8,y+12),fill=2)
   elif i==2:
    if release.startswith('mbc3'):clock(d,x+25,y+3,phase)
    elif release=='sram128':cartridge(d,x+24,y+5,phase)
    else:motor(d,x+18,y+2,phase)
   else:
    for j,h in enumerate([7,15,23,13,9]):d.rectangle((x+23+j*6,y+28-h,x+26+j*6,y+27),fill=2 if (j+phase)%3 else 3)
 elif scene==1:
  # Each port is wired to its own leg with square corners, so every route can be followed.
  for y in (76,87):d.rectangle((62,y,98,y+2),fill=3)
  for x in (68,74,80,86,92):d.rectangle((x-1,69,x+1,95),fill=3)
  d.rectangle((66,71,94,93),fill=3);d.rectangle((68,73,92,91),fill=1);d.rectangle((74,76,86,88),fill=3);d.rectangle((77,79,83,85),fill=0)
  def wire(*points):
   d.line(points,fill=2);d.line([(160-px,py) for px,py in points],fill=2)
  wire((20,62),(20,77),(61,77));wire((44,62),(44,67),(68,67),(68,68));wire((68,62),(68,65),(74,65),(74,68));d.line((80,62,80,68),fill=2)
  wire((20,103),(20,88),(61,88));wire((44,103),(44,98),(68,98),(68,96));wire((68,103),(68,100),(74,100),(74,96))
 elif scene==2:
  handheld(d,15,62);handheld(d,117,62);d.line([(28,62),(28,56),(130,56),(130,62)],fill=3,width=2)
  for j in range(3):
   x=45+(phase*6+j*24)%65;d.rectangle((x,55,x+4,58),fill=2)
 elif scene==3:motor(d,24+phase%2,61,phase)
 elif scene==4:
  d.rectangle((39,62,56,112),fill=3);d.rectangle((23,78,72,95),fill=3)
  d.rectangle((42,65,53,109),fill=1);d.rectangle((26,81,69,92),fill=1)
  for x,y in [(16,56),(64,56),(16,104),(64,104)]:d.rectangle((x,y,x+7,y+7),fill=1)
 return im

def encode_tile(im,tx,ty):
 data=[]
 for y in range(8):
  lo=hi=0
  for x in range(8):
   c=im.getpixel((tx*8+x,ty*8+y));lo=(lo<<1)|(c&1);hi=(hi<<1)|(c>>1)
  data.extend([lo,hi])
 return bytes(data)
def array(name,data):return 'static const uint8_t '+name+'[]={'+','.join(map(str,data))+'};\n'
def main():
 output='/* Generated original instrument drawings; tools/scenes.py. */\n'
 def draw(scene,release='mbc5'):
  union=[bytes(16)];maps=[];rect=(0,4,20,13) if scene in [0,5,6,7] else (1,6,18,8)
  for phase in range(4):
   im=picture(scene,phase,release);m=[]
   for y in range(rect[1],rect[1]+rect[3]):
    for x in range(rect[0],rect[0]+rect[2]):
     tile=encode_tile(im,x,y)
     if tile not in union:union.append(tile)
     m.append(0 if tile==bytes(16) else 112+union.index(tile)-1)
   maps.append(m)
  assert len(union)-1<=120,(scene,release,len(union))
  assert max(sum(a!=b for a,b in zip(old,new)) for old in maps for new in maps)<=32, "Animation update queue too small"
  print('scene',scene,release if scene in PER_RELEASE else 'shared','tiles',len(union)-1)
  return array('scene_tiles_'+str(scene),b''.join(union[1:]))+''.join(array('scene_map_'+str(scene)+'_'+str(phase),m) for phase,m in enumerate(maps)),(len(union)-1,*rect)
 shared={}
 for scene in range(SCENES):
  if scene not in PER_RELEASE:block,shared[scene]=draw(scene);output+=block
 for release,guard in RELEASES:
  output+=guard+'\n';sizes=dict(shared)
  for scene in PER_RELEASE:block,sizes[scene]=draw(scene,release);output+=block
  output+='static const uint8_t scene_sizes['+str(SCENES)+'][5]={'+','.join('{'+','.join(map(str,sizes[i]))+'}' for i in range(SCENES))+'};\n'
 output+='#endif\n'
 output+='static const uint8_t *const scene_tiles[]={'+','.join('scene_tiles_'+str(i) for i in range(SCENES))+'};\n'
 output+='static const uint8_t *const scene_maps['+str(SCENES)+'][4]={'+','.join('{'+','.join('scene_map_'+str(i)+'_'+str(f) for f in range(4))+'}' for i in range(SCENES))+'};\n'
 write_generated(ROOT/'src/scene_data.h',output)

if __name__=='__main__':main()
