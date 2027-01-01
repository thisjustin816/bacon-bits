"""Platform, Link, Rumble, SRAM, Display and Flicker change screens cleanly: every frame shows
the screen before, a blank body, or the finished screen after."""
import argparse
from pathlib import Path
from cart import Cart,ROMS
a=argparse.ArgumentParser();a.add_argument('--rom',type=Path,default=ROMS['mbc5']);args=a.parse_args()

# These bands leave out what moves: Flicker's figure, and SRAM's bank and byte count.
# The other views are compared whole.
WHOLE=((0,144),);BESIDE=((0,24),(80,144));STILL=((0,64),(88,136))

def change(c,key,name,rows=WHOLE):
 def shown():
  image=c.p.screen.image.convert('RGB')
  return tuple(image.crop((0,top,160,bottom)).tobytes() for top,bottom in ((0,24),(24,144))),b''.join(image.crop((0,top,160,bottom)).tobytes() for top,bottom in rows)
 def watch(frames):
  seen=[]
  for _ in range(frames):c.tick();seen.append(shown())
  return seen
 flat=lambda data:data==data[:3]*(len(data)//3)
 before=watch(100);c.p.button_press(key);during=watch(8);c.p.button_release(key);during+=watch(52);after=watch(100)
 old,new={view for _,view in before},{view for _,view in after};heads={head for (head,_),_ in before+after}
 assert not old&new,(name,'The press changed no screen')
 assert not any(flat(body) for (_,body),_ in after),(name,'The new screen is blank')
 stage=0
 for frame,((head,body),view) in enumerate(during):
  now=0 if view in old else 2 if view in new else 1
  assert now!=1 or flat(body) and (flat(head) or head in heads),(name,frame,'Half-drawn frame')
  assert now>=stage,(name,frame,'An earlier screen came back');stage=now
 assert stage==2,(name,'The new screen never finished')

for cgb in (True,False):
 mode='color' if cgb else 'monochrome'
 c=Cart(args.rom,cgb)
 try:
  change(c,'a',(mode,'Menu to Platform'));change(c,'select',(mode,'Platform to its first check'));change(c,'b',(mode,'Check to Platform'));change(c,'b',(mode,'Platform to menu'))
 finally:c.close()
 c=Cart(args.rom,cgb)
 try:c.go('Link');c.press('a',after=60);assert 'presets' in c.row(4),c.text();change(c,'a',(mode,'Link presets to setup'))
 finally:c.close()
 c=Cart(args.rom,cgb)
 try:
  c.go('Rumble');c.press('a',after=60);assert 'Rumble' in c.row(4),c.text()
  for step,key in enumerate(('right','up','a','b','up','b','down','b','b','start')):change(c,key,(mode,'Rumble',step,key))
 finally:c.close()
 c=Cart(args.rom,cgb)
 try:c.go('SRAM');c.preset(2);c.press('a',after=40);c.press('down');assert 'Confirm' in c.row(4),c.text();change(c,'a',(mode,'SRAM confirm to run'),STILL)
 finally:c.close()
 for preset,rows,name in ((2,WHOLE,'Display'),(1,BESIDE,'Flicker')):
  c=Cart(args.rom,cgb)
  try:
   c.go(name);c.preset(preset);c.tick(40)
   change(c,'a',(mode,name,'settings to view'),rows)
   if name=='Display':change(c,'left',(mode,name,'view to view'),rows)
   change(c,'b',(mode,name,'view to settings'),rows)
  finally:c.close()
print('Platform, Link, Rumble, SRAM, Display and Flicker change screens with no half-drawn frame, in color and monochrome')
