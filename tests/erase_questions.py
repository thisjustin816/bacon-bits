"""Every question that erases or sets the clock answers Yes to one button alone.

A and Start each answer once pressed by themselves and let go. Anything else
leaves every byte of every bank as it was: a worn button that stays down or
chatters, the four buttons that leave a test pressed one after the other in any
order, a set of buttons with one missing, and a button let go late.
"""
import argparse,concurrent.futures,io,itertools,random
from cart import ORDER,ROMS,Cart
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
 if 'Clock' in ORDER[variant]:yield from (('Clock',3,'Halt clock test?'),('Clock',4,'Change RTC time?'))
def ask(c,name,preset,words,key='a'):
 c.go(name);c.preset(preset);c.press(key,after=40);assert words in c.text(),(name,preset,c.text());assert c.row(12)[3]!=' ' and c.row(14)[3]==' ','The question does not start on No'
def unchanged(c,before,*context):
 assert saved(c)==before and not (c.syms.get('_ram_stage') and c.get('ram_stage')),(*context,'the save changed')
 assert not c.syms.get('_rtc_dirty') or not c.get('rtc_dirty'),(*context,'the clock was set')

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

class Question:
 """One question with the cursor on Yes, brought back for each way of pressing buttons."""
 def __init__(self,variant,cgb,name,preset,words):
  self.c=c=Cart(ROMS[variant],cgb);self.words=words;self.what=(variant,'CGB' if cgb else 'DMG',name,preset)
  fill(c);ask(c,name,preset,words);c.press('down');c.tick(20);assert c.row(14)[3]!=' ',c.text()
  self.before=saved(c);self.state=io.BytesIO();c.p.save_state(self.state)
 def play(self,events,rest=40):
  """events is (frame, button, down) in any order; every button is up by the end."""
  self.state.seek(0);self.c.p.load_state(self.state);now=0
  for at,button,down in sorted(events,key=lambda e:e[0]):
   if at>now:self.c.tick(at-now);now=at
   (self.c.p.button_press if down else self.c.p.button_release)(button)
  self.c.tick(rest)
 def refuses(self,events,*how):self.play(events);unchanged(self.c,self.before,*self.what,*how)
 def answers(self,events,*how):
  self.play(events);assert saved(self.c)!=self.before,(*self.what,*how,'Yes was not taken',self.c.text())

def chords(variant,cgb,name,preset,words):
 q=Question(variant,cgb,name,preset,words)
 try:
  # Alone, for as short or as long as a person holds it, and through a bounce at each end.
  for key in ('a','start'):
   for held in (3,8,90):q.answers([(0,key,True),(held,key,False)],key,held)
   q.answers([(0,key,True),(1,key,False),(2,key,True),(14,key,False),(15,key,True),(16,key,False)],key,'bouncing')
  # All four, then each three and each two of them: every order, close together or far apart, let go together, in order, or the first one last.
  for size in (4,3,2):
   for order in itertools.permutations(CHORD,size):
    if not {'a','start'}&set(order):continue
    for gap in (1,4,15):
     down=[(n*gap,key,True) for n,key in enumerate(order)];end=(size-1)*gap+10
     for late,name_ in ((0,'together'),(3,'in order'),(-20,'first one last')):
      up=[(end+(n*late if late>=0 else (size-1-n)*-late),key,False) for n,key in enumerate(order)]
      q.refuses(down+up,order,gap,name_)
  # A direction under the thumb, and a button that joins while the first is on its way up.
  for key in ('a','start'):
   for other in BUTTONS:
    if other==key:continue
    for joins in (1,3,9,12):q.refuses([(0,key,True),(10,key,False),(joins,other,True),(joins+8,other,False)],key,'then',other,joins)
 finally:q.c.close()

def main():
 a=argparse.ArgumentParser();a.add_argument('variant',nargs='?',choices=list(ROMS));args=a.parse_args();jobs=[]
 for variant in ([args.variant] if args.variant else ROMS):
  for question in questions(variant):
   jobs+=[(chords,variant,cgb,*question) for cgb in (True,False)]
   jobs+=[(check,variant,*question) for check in (never_confirms,opener_stays_down,yes_needs_a_new_press)]
 failures=[]
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
  runs=[(job,pool.submit(*job)) for job in jobs]
  for (check,*rest),run in runs:
   try:run.result()
   except AssertionError as error:failures.append(check.__name__);print('FAILED',check.__name__,rest,str(error.args)[:600],flush=True)
 assert not failures,f'{len(failures)} of {len(jobs)} failed'
 print(f'{len(jobs)} runs: no question that erases takes a Yes from anything but one button pressed and let go alone, in every bank and byte')

if __name__=='__main__':main()
