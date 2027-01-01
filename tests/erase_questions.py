"""Every question that writes to the cartridge answers Yes to one steady press alone.

A and Start each answer once held by themselves for six frames and let go.
Anything else leaves every byte of every bank as it was: two or more buttons
together or close together in any order, and then a stray pulse; pulses alone; a
worn button that stays down or chatters; and a button let go late. Any wrong
set also puts the cursor back on No. With each button dead or stuck in turn, the
rest can still answer.
"""
import argparse,concurrent.futures,io,itertools,random
from cart import ORDER,ROMS,Cart
from worn_buttons import Worn
BUTTONS=('up','down','left','right','a','b','select','start')
CHORD=('a','b','select','start')
# Save memory each header size code stands for, in 8 KiB banks.
BANKS={3:4,4:16,5:8}

def banks(c):return range(BANKS[c.rom.read_bytes()[0x149]])
# PyBoy refuses a slice that reaches the end of the bank, so the last byte is read by itself.
def saved(c):return [bytes(c.p.memory[bank,0xa000:0xbfff])+bytes([c.p.memory[bank,0xbfff]]) for bank in banks(c)]
def fill(c):
 rng=random.Random(9)
 for bank in banks(c):c.p.memory[bank,0xa000:0xbfff]=[rng.randrange(256) for _ in range(8191)];c.p.memory[bank,0xbfff]=0x80|bank
 assert [b[-1] for b in saved(c)]==[0x80|bank for bank in banks(c)],'The last byte of a bank was not filled'
# The questions that can change a cartridge: card, preset and the words of the question.
def questions(variant):
 yield from (('SRAM',preset,'Erase save RAM?') for preset in (2,3,4))
 if 'Clock' in ORDER[variant]:yield from (('Clock',3,'Halt clock test?'),('Clock',4,'Change RTC time?'),('Clock',None,'Restore RTC time?'))
def cut_off(c):
 """The record a clock test leaves in save memory when the console goes off during it."""
 record=[ord('R'),ord('T'),1,10,20,5,3,0]+[0]*7;check=0x96
 for value in record:check=(check<<1|check>>7)&255^value
 c.p.memory[0,0xbff0:0xbfff]=record;c.p.memory[0,0xbfff]=check
def ready(variant,preset,cgb=True):
 c=Cart(ROMS[variant],cgb);fill(c)
 if preset is None:cut_off(c)
 return c
def ask(c,name,preset,words,key='a'):
 c.go(name)
 if preset is not None:c.preset(preset)
 c.press(key,after=40);assert words in c.text(),(name,preset,c.text());assert c.row(12)[3]!=' ' and c.row(14)[3]==' ','The question does not start on No'
 assert c.row(17).strip()=='Hold A or Start',(name,preset,'does not say to hold the button',c.text())
def unchanged(c,before,*context):
 assert saved(c)==before and not (c.syms.get('_ram_stage') and c.get('ram_stage')),(*context,'the save changed')
 assert not c.syms.get('_rtc_dirty') or not c.get('rtc_dirty'),(*context,'the clock was set')

def never_confirms(variant,name,preset,words):
 for button in BUTTONS:
  for how in ('stuck at the question','stuck after moving','chatters'):
   c=ready(variant,preset);before=saved(c);rng=random.Random(button+how)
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
 c=ready(variant,preset);before=saved(c)
 try:
  c.go(name)
  if preset is not None:c.preset(preset)
  c.p.button_press('a');c.tick(400);assert words in c.text(),c.text();unchanged(c,before,name,preset,'held A')
  c.press('down');c.tick(200);assert words in c.text(),c.text();unchanged(c,before,name,preset,'held A on Yes')
  c.press('start');c.tick(60);assert words not in c.text() and saved(c)!=before,(name,preset,'Start could not answer with A stuck',c.text())
 finally:c.close()

def yes_needs_a_new_press(variant,name,preset,words):
 """A or Start pressed while Down is still held puts the cursor back on No; pressed just after Down came up, it does nothing."""
 for key in ('a','start'):
  for overlap in (True,False):
   c=ready(variant,preset);before=saved(c)
   try:
    ask(c,name,preset,words);c.p.button_press('down');c.tick(3)
    if overlap:c.p.button_press(key);c.tick(6);c.p.button_release('down')
    else:c.p.button_release('down');c.tick(2);c.p.button_press(key)
    c.tick(40);c.p.button_release(key);c.tick(30)
    assert words in c.text() and (c.row(14)[3]==' ')==overlap,(key,overlap,c.text());unchanged(c,before,name,preset,key,'with the move')
    if overlap:c.press('down')
    c.press(key);c.tick(60);assert words not in c.text() and saved(c)!=before,(name,preset,key,'Yes never answered',c.text())
   finally:c.close()

def worn(variant,name,preset,words):
 """With one button dead or stuck from power-on, the question is still reached, moved and answered."""
 for button in BUTTONS:
  for how in ('dead','stuck'):
   c=Worn(ROMS[variant],**{how:button});fill(c);before=saved(c)
   try:
    if preset is None:cut_off(c);before=saved(c)
    # A or Start opens the first card as it sticks.
    c.tick(90)
    if not c.menu():c.press('b',after=120)
    c.reach(name);c.press(c.opener,after=120);move='down' if c.usable('down') else 'up'
    if preset is not None:
     assert 'Manual' in c.text(),c.text()
     for _ in range(preset-1 if move=='down' else 6-preset):c.press(move)
     c.press(c.opener,after=120);c.press(c.opener,after=120)
    assert words in c.text(),(button,how,c.text());unchanged(c,before,name,preset,button,how)
    c.press(move);assert c.row(14)[3]!=' ',(button,how,'Yes out of reach',c.text())
    c.press(c.opener,after=120);assert words not in c.text() and saved(c)!=before,(name,preset,button,how,'no answer',c.text())
   finally:c.close()

def sticks_on_yes(variant,name,preset,words):
 """A button that sticks on Yes puts it back to No; asked again, the rest can answer."""
 for button in ('left','right','select'):
  c=ready(variant,preset);before=saved(c)
  try:
   ask(c,name,preset,words);c.press('down');c.p.button_press(button);c.tick(90);assert c.row(14)[3]==' ',(button,c.text())
   c.press('a',after=90);assert words not in c.text();unchanged(c,before,name,preset,button)
   if preset is None:continue
   c.press('a',after=90);assert words in c.text(),(button,c.text());c.press('down');c.press('a',after=60)
   assert saved(c)!=before,(name,preset,button,'no answer once it stuck',c.text())
  finally:c.close()

class Question:
 """One question with the cursor on Yes, brought back for each way of pressing buttons."""
 def __init__(self,variant,cgb,name,preset,words):
  self.c=c=ready(variant,preset,cgb);self.words=words;self.what=(variant,'CGB' if cgb else 'DMG',name,preset)
  ask(c,name,preset,words);c.press('down');c.tick(20);assert c.row(14)[3]!=' ',c.text()
  self.before=saved(c);self.state=io.BytesIO();c.p.save_state(self.state)
 def play(self,events,rest=40):
  """events is (frame, button, down) in any order; every button is up by the end."""
  self.state.seek(0);self.c.p.load_state(self.state);now=0
  for at,button,down in sorted(events,key=lambda e:e[0]):
   if at>now:self.c.tick(at-now);now=at
   (self.c.p.button_press if down else self.c.p.button_release)(button)
  self.c.tick(rest)
 def on_yes(self):return self.words in self.c.text() and self.c.row(14)[3]!=' '
 def refuses(self,events,*how,yes=None):
  """Nothing is written. yes says where the cursor must be: kept on Yes, or not."""
  self.play(events);unchanged(self.c,self.before,*self.what,*how)
  if yes is not None:assert self.on_yes()==yes,(*self.what,*how,'the cursor is on the wrong answer',self.c.text())
 def answers(self,events,*how):
  self.play(events);assert saved(self.c)!=self.before,(*self.what,*how,'Yes was not taken',self.c.text())

def pulse(at,key,held=1):return [(at,key,True),(at+held,key,False)]

def presses(variant,cgb,name,preset,words):
 """A and Start alone: too short, steady, bouncing and worn."""
 q=Question(variant,cgb,name,preset,words)
 try:
  for key in ('a','start'):
   other='start' if key=='a' else 'a'
   for held in (6,7,8,20,90,600):q.answers(pulse(0,key,held),key,held)
   for held in range(1,6):
    q.refuses(pulse(0,key,held),key,held,yes=True)
    for gap in (1,3,6,8,20):
     q.refuses([e for n in range(12) for e in pulse(n*(held+gap),key,held)],key,held,'every',gap,yes=True)
     q.refuses([e for n in range(12) for e in pulse(n*(held+gap),(key,other)[n&1],held)],key,held,'in turns',gap)
    # A short press leaves the question as it was, so a steady one still answers.
    q.answers(pulse(0,key,held)+pulse(held+12,key,8),key,held,'then steady')
   q.answers(pulse(0,key)+pulse(2,key,12)+pulse(15,key),key,'bouncing at both ends')
   for at in (1,3,5):q.refuses(pulse(0,key,10)+pulse(10+at,other),key,'then a pulse of',other,at,yes=False)
 finally:q.c.close()

def together(variant,cgb,name,preset,words):
 """Every set of two or more buttons at once, and every single button that has no place here, followed by a stray pulse."""
 q=Question(variant,cgb,name,preset,words)
 try:
  sets=[set_ for size in (2,3,4) for set_ in itertools.combinations(BUTTONS,size) if size==2 or not set(set_)-set(CHORD)]+[('left',),('right',),('select',),('b',),BUTTONS]
  for set_ in sets:
   for held in (1,9,40):
    down=[(0,key,True) for key in set_]+[(held,key,False) for key in set_]
    q.refuses(down,set_,held,yes=False)
    for key in ('a','start'):
     for after in (3,8):q.refuses(down+pulse(held+after,key),set_,held,'then a pulse of',key,after,yes=False)
 finally:q.c.close()

def chords(variant,cgb,name,preset,words):
 """The four buttons that leave a test, and each three and two of them, pressed one after the other."""
 q=Question(variant,cgb,name,preset,words)
 try:
  for size in (4,3,2):
   for order in itertools.permutations(CHORD,size):
    for gap in (1,4,15):
     down=[(n*gap,key,True) for n,key in enumerate(order)];end=(size-1)*gap+10
     for late,name_ in ((0,'together'),(3,'in order'),(-20,'first one last')):
      up=[(end+(n*late if late>=0 else (size-1-n)*-late),key,False) for n,key in enumerate(order)]
      q.refuses(down+up,order,gap,name_,yes=False)
      if late==0:
       for key in ('a','start'):q.refuses(down+up+pulse(end+8,key),order,gap,name_,'then a pulse of',key,yes=False)
  # Any other button that joins a steady press, or comes before its release has settled.
  for key in ('a','start'):
   for other in BUTTONS:
    if other==key:continue
    for joins in (1,3,9,12):q.refuses(pulse(0,key,10)+pulse(joins,other,8),key,'then',other,joins,yes=False)
 finally:q.c.close()

def report(variant):
 """The Report's question writes nothing either way: a tap answers it, and two buttons put it back on No."""
 for cgb in (True,False):
  c=Cart(ROMS[variant],cgb);fill(c);before=saved(c)
  try:
   def at_yes():
    c.press('a',after=40);assert 'Read save RAM?' in c.text() and not c.row(17).strip(),c.text();c.press('down');c.tick(10);assert c.row(14)[3]!=' ',c.text()
   def until(words):
    for _ in range(400):
     if words in c.text():return
     c.tick(4)
    raise AssertionError((variant,'never said',words,c.text()))
   c.go('Report');c.press('a');until('A: read save RAM');c.tick(20)
   for pair in (('a','select'),('start','select'),('a','start')):
    at_yes();c.hold(pair,9);c.tick(8);assert c.row(14)[3]==' ',(pair,c.text());c.press('a',held=1,after=60);assert 'Not read' in c.text(),(pair,c.text());assert saved(c)==before
   at_yes();c.press('a',held=1);until('Nothing written');assert saved(c)==before,'The Report changed the save'
  finally:c.close()

def main():
 a=argparse.ArgumentParser();a.add_argument('variant',nargs='?',choices=list(ROMS));args=a.parse_args();jobs=[]
 for variant in ([args.variant] if args.variant else ROMS):
  for question in questions(variant):
   jobs+=[(check,variant,cgb,*question) for check in (presses,together,chords) for cgb in (True,False)]
   jobs+=[(check,variant,*question) for check in (never_confirms,opener_stays_down,yes_needs_a_new_press,worn,sticks_on_yes)]
  jobs.append((report,variant))
 failures=[]
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(job,pool.submit(*job)) for job in jobs]
  for (check,*rest),run in runs:
   try:run.result()
   except AssertionError as error:failures.append(check.__name__);print('FAILED',check.__name__,rest,str(error.args)[:600],flush=True)
 assert not failures,f'{len(failures)} of {len(jobs)} failed'
 print(f'{len(jobs)} runs: no question that writes takes a Yes from anything but A or Start held alone for six frames and let go, in every bank and byte')

if __name__=='__main__':main()
