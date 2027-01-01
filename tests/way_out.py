"""The way out with the D-pad alone: Up, Up, Down, Down, Left, Right, Left, Right.

It works in every card, at rest and running, for taps as short as two frames,
and the return dialog takes its answer from the D-pad too. Whatever the presses
changed on the way is back afterward. Any other button in between, and any
change of screen that the D-pad did not make, starts it over.
"""
import argparse,concurrent.futures
from cart import ROMS
from worn_buttons import ASKS,CHORD,CODE,RUNS,Worn

def enter(c,name,run=False):c.reach(name);c.enter(run)
def tap(c,keys,held=8,after=8):
 for key in keys:c.press(key,held,after)
def dialog(c):return 'Continue' in c.text() and 'Test menu' in c.text()
def to_menu(c,name):
 """Finish the way out, through the dialog where there is one, with the D-pad alone."""
 c.tick(150)
 if name in ASKS:
  assert dialog(c),(name,'No dialog',c.text());c.press('down');c.tick(40);c.press('right',after=120)
 assert c.menu() and c.order[c.get('selected_test')]==name,(name,'did not give the menu back',c.text())

# What the D-pad sets on a page that draws it as a picture.
PICTURED={'Audio':('tone_voice','tone_index','tone_level','tone_output'),'Cart LED':('led_mode',),'Infrared':('ir_mode',),'Flicker':('flicker_pattern',),'Buttons':('button_pick','button_threshold')}
# Rows of Clock that show what was read.
READ=('Ticks','Samples','Changed','Flags','Restore')
def settings(c,name):
 """What every page of settings shows past its cursor, ending on the page it began on."""
 if name=='Rumble':return list(c.p.memory[0xc000:0xc006])+list(c.p.memory[0xc018:0xc01f])
 found=[c.get(symbol) for symbol in PICTURED.get(name,())]
 if name=='Buttons':return found
 first,listed=None,[]
 for _ in range(4):
  title=c.row(4)
  if title==first:break
  first=first or title
  # A page of settings has its cursor in the first column.
  if any(c.row(y)[1]!=' ' and c.row(y)[2]!='#' for y in (6,8,10,12)) and '/' in title or 'Set' in title:listed.append([c.row(y)[2:19] for y in (6,8,10,12) if c.row(y)[2:10].strip() not in READ])
  c.press('select',after=30)
 return found+sorted(listed)

def put_back(variant,cgb):
 """From every page and row, at rest and running, the settings are as they were before the way out."""
 c=Worn(ROMS[variant],cgb)
 try:
  for name in c.order:
   if name in ('Platform','Report') or not cgb and name=='Infrared':continue
   enter(c,name);before=settings(c,name);assert before,(name,'shows no settings')
   for page in range(1 if name=='Rumble' else 4):
    for row in range(1 if name in ('Rumble','Buttons') else 4):
     c.tick(130)
     for _ in range(page):c.press('select',after=30)
     for _ in range(row):c.press('down',after=130)
     # A row or a voice chosen by those presses is the person's own.
     want=settings(c,name) if name in PICTURED else before
     c.tick(130);tap(c,CODE);to_menu(c,name);enter(c,name);got=settings(c,name)
     assert got==want,(name,page,row,'the way out changed a setting',[pair for pair in zip(want,got) if pair[0]!=pair[1]]);before=got
   if name in RUNS:
    c.press('a',after=90);assert c.get(RUNS[name]),(name,'not running');tap(c,CODE);to_menu(c,name);enter(c,name);got=settings(c,name)
    # Cart LED's first preset goes round the colors by itself.
    if name=='Cart LED':got,before=got[:1],before[:1]
    assert got==before,(name,'changed a setting while it ran',before,got)
   c.leave() if name in ASKS else c.press('b',after=120)
   assert c.menu(),(name,c.text())
 finally:c.close()

def starts_over(variant,cgb):
 """One other button anywhere in the code keeps the test open, and so does a change of page or a run that ends."""
 c=Worn(ROMS[variant],cgb)
 try:
  for name,others in (('SRAM',('select',)),('Buttons',CHORD),('Burn in',('select',)),('Link',('select',))):
   for other in others:
    for at in range(1,8):
     enter(c,name);tap(c,CODE[:at]);c.press(other,after=8);tap(c,CODE[at:]);c.tick(150)
     assert not c.menu() and not dialog(c),(name,other,at,'The code still counted',c.text())
     # The whole code after that still works.
     tap(c,CODE);to_menu(c,name)
  # A test that ends by itself between two presses.
  def result(c):
   for n in range(20000):
    if 'SRAM result' in c.text():return n
    c.tick()
   raise AssertionError('No result')
  c.close();c=Worn(ROMS[variant],cgb);c.go('SRAM');c.preset(2)
  def write():c.press('a',after=40);c.press('down',after=20);c.press('a',after=0)
  write();length=result(c);assert length>100,length;c.press('b',after=60)
  write();c.tick(length-52);assert 'SRAM result' not in c.text(),c.text()
  tap(c,CODE[:4],6,6);result(c);tap(c,CODE[4:],6,6);c.tick(150);assert not c.menu(),'The result came between two presses and the code still counted'
  c.press('b',after=60);c.press('b',after=120);assert c.menu()
  # Two seconds between presses is too long.
  enter(c,'SRAM');tap(c,CODE[:4]);c.tick(125);tap(c,CODE[4:]);c.tick(150);assert not c.menu(),'A slow code still counted';c.press('b',after=120)
 finally:c.close()

def short_taps(variant,cgb):
 """Taps of two frames leave every running test, wherever in its update they fall. Link, which
 reads the pad between packets, needs four."""
 c=Worn(ROMS[variant],cgb);missed=[]
 try:
  for name in c.order:
   if name not in RUNS or not cgb and name=='Infrared':continue
   for phase in range(8):
    enter(c,name);c.press('a',after=90+phase);assert c.get(RUNS[name]),(name,'not running',c.text())
    tap(c,CODE,4 if name=='Link' else 2,8)
    try:to_menu(c,name)
    except AssertionError as error:
     missed.append((name,phase));c.press('b',after=150)
     if not c.menu():c.press('b',after=150)
     if not c.menu():c.leave()
  # Slowdown sleeps through most of a two-frame tap at its heaviest loads.
  for load in (20,40):
   for fast in ((0,1) if cgb else (0,)):
    for pattern in range(3):
     for phase in range(8):
      enter(c,'Slowdown')
      for symbol,value in (('slow_load',load),('slow_fast',fast),('slow_pattern',pattern)):c.p.memory[c.syms['_'+symbol]]=value
      c.press('a',after=90+phase);assert c.get('slow_running');tap(c,CODE,2,8);c.tick(150)
      if not c.menu():
       missed.append(('Slowdown',load*5,fast,pattern,phase));c.press('b',after=150)
       if not c.menu():c.press('b',after=150)
 finally:c.close()
 assert not missed,(len(missed),missed)

def answers_itself(variant,cgb):
 """The dialog takes Right, but not the presses a thumb makes straight after the code."""
 for name in ASKS:
  c=Worn(ROMS[variant],cgb)
  if name not in c.order:c.close();continue
  try:
   # Going on with the D-pad, as someone testing it does, answers nothing.
   enter(c,name);tap(c,CODE)
   for _ in range(6):tap(c,('right','left'),6,6)
   assert dialog(c),(name,'The next presses answered',c.text())
   # Right held on from the last press answers nothing either.
   c.close();c=Worn(ROMS[variant],cgb);enter(c,name);tap(c,CODE[:7]);c.p.button_press('right');c.tick(200);assert dialog(c),(name,'A held Right answered',c.text());c.p.button_release('right');c.tick(60);assert dialog(c)
   # Continue goes back to the test, with the D-pad alone.
   c.press('right',after=90);assert not dialog(c) and not c.menu(),(name,'Continue did not go back',c.text())
   if name=='Link':assert 'Link setup' in c.row(4),c.text()
   tap(c,CODE);to_menu(c,name)
  finally:c.close()

def main():
 a=argparse.ArgumentParser();a.add_argument('variant',nargs='?',choices=list(ROMS));args=a.parse_args()
 jobs=[(check,variant,cgb) for variant in ([args.variant] if args.variant else ROMS) for check in (put_back,starts_over,short_taps,answers_itself) for cgb in (True,False)];failures=0
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(job,pool.submit(*job)) for job in jobs]
  for (check,*rest),run in runs:
   try:run.result()
   except AssertionError as error:failures+=1;print('FAILED',check.__name__,rest,str(error.args)[:900],flush=True)
 assert not failures,f'{failures} of {len(jobs)} failed'
 print(f'{len(jobs)} runs: the D-pad alone leaves every test with taps of two frames, puts the settings back, and starts over after any other button')

if __name__=='__main__':main()
