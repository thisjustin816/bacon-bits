"""Wave RAM must match the drawn shape on a monochrome Game Boy, where a trigger
on a running channel corrupts it, and Platform must name a Super Game Boy."""
from pathlib import Path
import argparse,concurrent.futures
import numpy as np
from cart import ROOT,symbols
from libretro import SameBoy
a=argparse.ArgumentParser();a.add_argument('--core',type=Path,required=True);a.add_argument('--build',type=Path,default=ROOT/'build');args=a.parse_args()
ROM=args.build/'bacon-bits.gbc'
def row(p,y):
 v=p.vram();return ''.join(chr(t+32) if t<96 else '#' for t in v[0x1800+y*32:0x1814+y*32])
def wave(model,index):
 syms=symbols(ROM);p=SameBoy(args.core,ROM,model=model);get=lambda n:p.read(syms['_'+n])[0]
 def tap(key,held=3,after=4):p.held={p.BUTTONS[key]};p.tick(held);p.held=set();p.tick(after)
 def loud():
  p.capture=True;p.samples.clear();p.tick(20);p.capture=False
  return np.std(np.frombuffer(b''.join(p.samples),dtype=np.int16).astype(float))
 try:
  p.tick(600)
  for _ in range(3):p.press('right')
  p.press('a');p.press('a');p.tick(30)      # Low end: sine at full level
  for _ in range(index):tap('right')
  assert get('tone_index')==index;p.press('a');tap('down');shape=bytes(p.read(0xff30,16));assert loud()>1
  for n in range(120):
   tap('left' if n%2==0 else 'right');now=bytes(p.read(0xff30,16));assert now==shape,(model,index,n,shape.hex(),now.hex())
  # Muting and stopping leave the channel running; both must still go quiet and come back.
  for _ in range(3):tap('left')
  assert get('tone_level')==0 and loud()<1;tap('right');assert loud()>1
  p.press('a');assert loud()<1;p.press('a');assert loud()>1 and bytes(p.read(0xff30,16))==shape
 finally:p.close()
def platform(model,name):
 p=SameBoy(args.core,ROM,model=model)
 try:p.tick(700);p.press('a');p.tick(120);text='\n'.join(row(p,y) for y in range(18));assert name in text,(model,text)
 finally:p.close()
jobs=[(wave,m,i) for m,i in (('Game Boy',11),('Game Boy',22),('Game Boy',33),('Game Boy Color',33))]+[(platform,m,n) for m,n in (('Super Game Boy','SGB1'),('Super Game Boy 2','SGB2'),('Game Boy','DMG'),('Game Boy Color','CGB'))]
def run(job):
 try:job[0](*job[1:]);return None
 except AssertionError as e:return str(e)
with concurrent.futures.ProcessPoolExecutor(4) as pool:
 failed=0
 for job,error in zip(jobs,pool.map(run,jobs)):
  print(job[0].__name__,*job[1:],'FAIL '+error[:500] if error else 'passed',flush=True);failed+=bool(error)
if failed:raise SystemExit(f'{failed} failed')
print('SameBoy readings: wave RAM keeps its shape and Super Game Boys are named')
