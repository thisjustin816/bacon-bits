"""Every instrument with one button dead or stuck, and every question with one worn button.

A dead button is never pressed. A stuck one is down from the start of the
session. With either, each card must still open, run and give the menu back.
A stuck button, or one that chatters, must never answer Yes to a question that
erases. In Buttons the D-pad way out must not disturb the counts, and ordinary
testing must never set it off.
"""
from pathlib import Path
import argparse,concurrent.futures,random
from cart import ORDER,ROMS,Cart,base,variant_of
BUTTONS=('up','down','left','right','a','b','select','start')
OPPOSITE={'up':'down','down':'up','left':'right','right':'left'}
CODE=('up','up','down','down','left','right','left','right')
CHORD=('a','b','select','start')
# These need all four buttons held to leave, since B is part of what they do.
ASKS=('Buttons','Link','Rumble')
# A second press starts these without changing anything a person keeps.
RUNS=('Audio','Display','Cart LED','Infrared','Flicker','Slowdown','Burn in')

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
  if run and name in RUNS and self.opener=='a':self.press('a',after=90)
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
   for run in (False,True) if name in RUNS else (False,):
    c.reach(name);c.enter(run);c.leave()
  if button!='a':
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
   for run in (False,True) if name in RUNS else (False,):c.reach(name);c.enter(run);c.leave()
  c.reach('SRAM');c.press('a',after=60);c.code();c.tick(150);assert c.menu(),('A list of presets kept the person',c.text())
 finally:c.close()

def saved(c):return [bytes(c.p.memory[bank,0xa000:0xbfff]) for bank in range(4)]
def fill(c):
 rng=random.Random(9)
 for bank in range(4):c.p.memory[bank,0xa000:0xc000]=[rng.randrange(256) for _ in range(8192)]
# The questions that can change a cartridge: card, preset and the words of the question.
def questions(variant):
 yield from (('SRAM',preset,'Erase save RAM?') for preset in (2,3,4))
 if 'Clock' in ORDER[variant]:yield from (('Clock',3,'Halt clock test?'),('Clock',4,'Change RTC time?'))
def ask(c,name,preset,words,key='a'):
 c.go(name);c.preset(preset);c.press(key,after=40);assert words in c.text(),(name,preset,c.text());assert c.row(11)[3]!=' ' and c.row(13)[3]==' ','The question does not start on No'
def unchanged(c,before,*context):
 assert saved(c)==before and not (c.syms.get('_ram_stage') and c.get('ram_stage')),(*context,'the save changed')

def never_confirms(variant,name,preset,words):
 for button in BUTTONS:
  for how in ('stuck at the question','stuck after moving','chatters'):
   c=Cart(ROMS[variant]);fill(c);before=saved(c);rng=random.Random(button+how)
   try:
    ask(c,name,preset,words)
    if how=='stuck after moving':
     # The button goes down on Yes at the worst moment: together with the press that chose it.
     if button in ('up','down'):c.close();c=None;continue
     c.p.button_press('down');c.p.button_press(button);c.tick(8);c.p.button_release('down');c.tick(500)
     # One press of A or Start is a fresh one only when its button came up first, so it must not answer here.
     assert button in ('b','a','start') or words in c.text(),(button,c.text());unchanged(c,before,name,preset,button,how)
    elif how=='stuck at the question':c.p.button_press(button);c.tick(700);unchanged(c,before,name,preset,button,how)
    else:
     for _ in range(160):c.p.button_press(button);c.tick(rng.randint(1,4));c.p.button_release(button);c.tick(rng.randint(1,4))
     c.tick(60);unchanged(c,before,name,preset,button,how)
   finally:
    if c:c.close()

def opener_stays_down(variant,name,preset,words):
 """A sticks as it opens the question. It must not answer; Down then Start still can."""
 c=Cart(ROMS[variant]);fill(c);before=saved(c)
 try:
  c.go(name);c.preset(preset);c.p.button_press('a');c.tick(400);assert words in c.text(),c.text();unchanged(c,before,name,preset,'held A')
  c.press('down');c.tick(200);assert words in c.text(),c.text();unchanged(c,before,name,preset,'held A on Yes')
  c.press('start');c.tick(60);assert words not in c.text() and saved(c)!=before,(name,preset,'Start could not answer with A stuck',c.text())
 finally:c.close()

def yes_needs_a_new_press(variant,name,preset,words):
 """A and Start pressed within six frames of the move to Yes do nothing; a later press answers."""
 for key in ('a','start'):
  c=Cart(ROMS[variant]);fill(c);before=saved(c)
  try:
   ask(c,name,preset,words);c.p.button_press('down');c.tick(3);c.p.button_press(key);c.tick(6);c.p.button_release('down');c.tick(40);c.p.button_release(key);c.tick(30)
   assert words in c.text(),(key,c.text());unchanged(c,before,name,preset,key,'with the move')
   c.press(key);c.tick(60);assert words not in c.text() and saved(c)!=before,(name,preset,key,'Yes never answered',c.text())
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
  jobs+=[(check,variant,*question) for check in (never_confirms,opener_stays_down,yes_needs_a_new_press) for question in questions(variant)]
 failures=[]
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(job,pool.submit(*job)) for job in jobs]
  for (check,*rest),run in runs:
   try:run.result()
   except AssertionError as error:failures.append((check.__name__,rest,error.args));print('FAILED',check.__name__,rest,str(error.args)[:900],flush=True)
 assert not failures,f'{len(failures)} of {len(jobs)} failed'
 print(f'{len(jobs)} runs: every card opens and gives the menu back with any one button dead or stuck, no worn button answers a question that erases, and the D-pad way out leaves Buttons alone')

if __name__=='__main__':main()
