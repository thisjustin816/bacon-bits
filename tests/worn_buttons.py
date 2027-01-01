"""Every instrument with one button dead or stuck.

A dead button is never pressed. A stuck one is down from the start of the
session. With either, each card must still open, run its test and give the menu
back. In Buttons the D-pad way out must not disturb the counts, and ordinary
testing must never set it off. Questions that erase are in erase_questions.py.
"""
import argparse,concurrent.futures
from cart import ROMS,Cart
BUTTONS=('up','down','left','right','a','b','select','start')
OPPOSITE={'up':'down','down':'up','left':'right','right':'left'}
CODE=('up','up','down','down','left','right','left','right')
CHORD=('a','b','select','start')
# These need all four buttons held to leave, since B is part of what they do.
ASKS=('Buttons','Link','Rumble')
# What is set while each of these runs, started by A or Start alone.
RUNS={'Audio':'tone_playing','Display':'display_running','Cart LED':'led_active','Infrared':'ir_running','Flicker':'flicker_running','Slowdown':'slow_running','Burn in':'burn_running','Clock':'rtc_running','Link':'running'}
# These work through a job instead, and show a word of their own once started.
JOBS={'SRAM':'SRAM result','Printer':'No printer','Report':'Nothing written','Big ROM':'Pass','Platform':'Probe'}

class Worn(Cart):
 """A console with one worn button. Pressing a dead or stuck one is a mistake in the test."""
 def __init__(self,rom,cgb=True,dead=None,stuck=None):
  super().__init__(rom,cgb);self.dead,self.stuck=dead,stuck
  if stuck:self.p.button_press(stuck);self.tick(30)
  self.opener='start' if 'a' in (dead,stuck) else 'a'
 def press(self,key,held=8,after=24):
  assert key not in (self.dead,self.stuck),('The route used the worn button',key);super().press(key,held,after)
 def usable(self,*keys):return not {self.dead,self.stuck}&set(keys)
 def menu(self):return 'of 4' in self.row(17)
 def reach(self,name):
  test=self.order.index(name);way='right' if self.usable('right') else 'left'
  for _ in range(len(self.order)+1):
   if self.get('selected_test')==test:return
   self.press(way)
  raise AssertionError(('Never reached',name,self.dead,self.stuck))
 def enter(self,run=False):
  """Open the card, take the first preset where there is a list, and start what starts."""
  name=self.order[self.get('selected_test')]
  self.press(self.opener,after=100);assert not self.menu(),(name,'did not open',self.dead,self.stuck)
  if 'presets' in self.row(4):self.press(self.opener,after=100);assert 'presets' not in self.row(4),(name,'no preset chosen',self.text())
  # Infrared says at once that an original Game Boy has no port, and runs nothing.
  if not run or 'No CGB IR port' in self.text():return
  if name=='Report':
   for _ in range(200):
    if 'read save RAM' in self.text():break
    self.tick(4)
   self.tick(20)
  self.press(self.opener,after=90)
  if name in RUNS:assert self.get(RUNS[name]),(name,'did not start',self.dead,self.stuck,self.text())
  else:
   if name=='Report':self.press('down' if self.usable('down') else 'up');self.press(self.opener)
   for _ in range(1200):
    if JOBS[name] in self.text():return
    self.tick(4)
   raise AssertionError((name,'did not start',self.dead,self.stuck,self.text()))
 def code(self):
  for key in CODE:self.press(key,after=8)
 def answer_menu(self):
  self.tick(100);assert 'Test menu' in self.text(),('No dialog',self.dead,self.stuck,self.text())
  self.press('down' if self.usable('down') else 'up');self.press(self.opener,after=120)
 def leave(self):
  name=self.order[self.get('selected_test')]
  if name in ASKS:
   if self.usable(*CODE):self.code()
   else:
    for key in CHORD:self.p.button_press(key)
    self.tick(75)
    for key in CHORD:self.p.button_release(key)
   self.answer_menu()
  elif self.usable('b'):
   for _ in range(3):
    if self.menu():break
    self.press('b',after=120)
  else:self.code();self.tick(200)
  assert self.menu() and self.order[self.get('selected_test')]==name,(name,'did not give the menu back',self.dead,self.stuck,self.text())

def every_card(variant,cgb,kind,button):
 c=Worn(ROMS[variant],cgb,**{kind:button})
 try:
  for name in c.order:
   for run in (False,True) if name in RUNS or name in JOBS else (False,):
    c.reach(name);c.enter(run);c.leave()
  # A stuck button does not end a Slowdown run on its first update.
  c.reach('Slowdown');c.enter(True);c.tick(120);assert c.get('slow_running'),(kind,button,'ended the run by itself',c.text());c.leave()
  # The worn button can also be shown: a stuck one is drawn as held in Buttons and counts once a visit, and a dead one never counts.
  c.reach('Buttons');c.enter();c.tick(60);index=c.syms['_button_presses'];bit={'right':0,'left':1,'up':2,'down':3,'a':4,'b':5,'select':6,'start':7}[button]
  if kind=='stuck':assert c.get('bb_raw')>>bit&1,('Buttons does not see the stuck button',button)
  assert int.from_bytes(bytes(c.p.memory[index+bit*4:index+bit*4+4]),'little')<=2*(kind=='stuck'),('The worn button counted',button)
 finally:c.close()

def code_everywhere(variant,cgb):
 """The D-pad alone gives the menu back from every card, at rest and running, without an uncovered half-drawn screen."""
 c=Worn(ROMS[variant],cgb,dead='b')
 try:
  for name in c.order:
   for run in (False,True) if name in RUNS or name in JOBS else (False,):c.reach(name);c.enter(run);c.leave()
  c.reach('SRAM');c.press('a',after=60);c.code();c.tick(150);assert c.menu(),('A list of presets kept the person',c.text())
 finally:c.close()

def buttons_page(variant):
 """Buttons counts what is pressed, and nothing but the exact code opens the dialog."""
 at=lambda c:[int.from_bytes(bytes(c.p.memory[c.syms['_button_presses']+4*n:c.syms['_button_presses']+4*n+4]),'little') for n in range(8)]
 BIT={'right':0,'left':1,'up':2,'down':3,'a':4,'b':5,'select':6,'start':7}
 for page in (1,4):
  c=Cart(ROMS[variant])
  try:
   c.go('Buttons');c.preset(page);want=at(c)
   def tap(*keys,held=6,after=6):
    for key in keys:c.p.button_press(key)
    c.tick(held)
    for key in keys:c.p.button_release(key)
    c.tick(after)
    for key in keys:want[BIT[key]]+=1
   # What a person testing a D-pad does: each way several times, both circles, every diagonal held, and opposite ways in turn.
   for key in ('up','down','left','right'):
    for _ in range(6):tap(key)
   for ring in (('up','right','down','left')*3,('up','left','down','right')*3):
    for key in ring:tap(key)
   for pair in (('up','right'),('up','left'),('down','right'),('down','left')):
    for _ in range(3):tap(*pair,held=90)
   for _ in range(8):tap('left');tap('right')
   for _ in range(8):tap('up');tap('down')
   # The code with a diagonal in it, with one press too few, and too slowly.
   for key in CODE[:3]:tap(key)
   tap('down','left')
   for key in CODE[4:]:tap(key)
   for key in CODE[:7]:tap(key)
   tap('up')
   for key in CODE[:4]:tap(key)
   c.tick(180)
   for key in CODE[4:]:tap(key)
   assert 'Test menu' not in c.text() and c.get('selected_test')==c.order.index('Buttons'),(page,'Testing the D-pad left the test',c.text())
   assert at(c)==want,(page,'Counts differ from the presses made',at(c),want)
   c.tick(150)
   # A held on its own, as when it is stuck, does not stop the code; the dialog keeps the counts.
   for key in CODE:tap(key)
   c.tick(80);assert 'Continue' in c.text() and 'Test menu' in c.text(),(page,'The code did not open the dialog',c.text())
   c.press('start',after=60);assert 'Test menu' not in c.text() and at(c)==want,(page,'Continue changed the counts',at(c),want)
  finally:c.close()

def main():
 a=argparse.ArgumentParser();a.add_argument('variant',nargs='?',choices=list(ROMS));args=a.parse_args();jobs=[]
 for variant in ([args.variant] if args.variant else ROMS):
  jobs+=[(every_card,variant,True,kind,button) for kind in ('dead','stuck') for button in BUTTONS]
  jobs+=[(code_everywhere,variant,cgb) for cgb in (True,False)]+[(buttons_page,variant)]
 failures=[]
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(job,pool.submit(*job)) for job in jobs]
  for (check,*rest),run in runs:
   try:run.result()
   except AssertionError as error:failures.append((check.__name__,rest,error.args));print('FAILED',check.__name__,rest,str(error.args)[:900],flush=True)
 assert not failures,f'{len(failures)} of {len(jobs)} failed'
 print(f'{len(jobs)} runs: every card opens, runs its test and gives the menu back with any one button dead or stuck, and the D-pad way out leaves Buttons alone')

if __name__=='__main__':main()
