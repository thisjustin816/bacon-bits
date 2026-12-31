"""Readings that change on a page already shown never show a letter half old and half new."""
import argparse
from pathlib import Path
import numpy as np
from cart import Cart,REPORT,ROMS,base
a=argparse.ArgumentParser();a.add_argument('--rom',type=Path,help='run Clock and Burn In alone on another build of --variant');a.add_argument('--variant',choices=ROMS,default='mbc3');args=a.parse_args()

def split(old,now,new):
 """The cell holds the top of one letter and the bottom of the other."""
 if (now==old).all() or (now==new).all():return False
 return any(((now[:line]==x[:line]).all() and (now[line:]==y[line:]).all()) for line in range(1,8) for x,y in ((old,new),(new,old)))

def watch(c,frames,name):
 def cells():
  image=c.p.screen.ndarray[:,:,:3].astype(np.int32)
  return (image[:,:,0]<<16|image[:,:,1]<<8|image[:,:,2]).reshape(18,8,20,8).transpose(0,2,1,3).copy()
 old=cells();c.tick();now=cells();changes=0;bad=[]
 for frame in range(frames):
  c.tick();new=cells();moved=(now!=old).any((2,3));changes+=bool(moved.any())
  for y,x in zip(*np.nonzero(moved&(now!=new).any((2,3)))):
   if split(old[y,x],now[y,x],new[y,x]):bad.append((frame,int(x),int(y)))
  old,now=now,new
 assert changes,(name,'Nothing changed, so nothing was tested',c.text())
 assert not bad,(name,'Half-changed letters at frame, column, row',len(bad),bad[:6])

assert split(np.zeros((8,8)),np.vstack([np.ones((3,8)),np.zeros((5,8))]),np.ones((8,8)))
failures=[]
def check(*work):
 try:watch(*work)
 except AssertionError as problem:
  if not args.rom:raise
  print('FAIL',problem);failures.append(problem)

for variant in ([args.variant] if args.rom else ROMS):
 rom=args.rom or ROMS[variant]
 for cgb in (True,False):
  mode=(variant,'color' if cgb else 'monochrome')
  if not args.rom:
   c=Cart(rom,cgb)
   try:
    c.go(REPORT[variant]);c.press('a',after=30);assert 'Cart report' in c.text(),c.text();check(c,620,(*mode,'Report'))
    assert 'good' in c.text(),c.text()
   finally:c.close()
  if base(variant)=='mbc3':
   c=Cart(rom,cgb)
   try:c.go(2);c.preset(1);check(c,900,(*mode,'Clock'))
   finally:c.close()
  for page in (0,1):
   c=Cart(rom,cgb)
   try:
    c.go(7);c.preset(1);c.press('a')
    if page:c.press('select')
    assert 'Burn run' in c.text() or 'No failure' in c.text(),c.text();check(c,600,(*mode,'Burn In',page+1))
   finally:c.close()
if failures:raise SystemExit(1)
print('Report, Clock and Burn In change their readings one whole letter at a time, in color and monochrome')
