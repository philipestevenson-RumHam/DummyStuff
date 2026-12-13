import sys;sys.path.insert(0,'.')
from mock_backend import *
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':1280,'height':800});ctx.route('**/rest/v1/rpc/*',handler)
    host=ctx.new_page();host.set_default_timeout(10000);errs=[];host.on('pageerror',lambda e:errs.append('H '+str(e)));host.on('dialog',lambda d:d.accept())
    host.goto('file:///mnt/user-data/outputs/index.html');host.wait_for_timeout(600)
    host.evaluate("localStorage.setItem('rh_home',JSON.stringify({url:'https://fake.supabase.co',key:'eyJfake',player:'https://x/player.html'}))")
    host.reload();host.wait_for_timeout(600)
    host.evaluate("""(()=>{const d=JSON.parse(JSON.stringify(quiz));const q=d.rounds[0].questions;
      q[0].qtype='letter';q[0].qanswer='C';q[0].evil=3;q[0].fasttrack=true;q[0].question='Capital of Australia?';d.title='T';loadQuiz(d)})()""")
    host.evaluate("openHome()");host.click('#homeBody .close:text("Start room")');host.wait_for_timeout(700);code=host.evaluate("home.cfg.code");host.evaluate("closeHome()")
    pls=[]
    def join(n):
        c2=b.new_context(viewport={'width':390,'height':780});c2.route('**/rest/v1/rpc/*',handler);pg=c2.new_page();pg.set_default_timeout(10000)
        pg.goto(f'file:///mnt/user-data/outputs/player.html?r={code}&u=https://fake.supabase.co&k=eyJfake');pg.fill('#tn',n);pg.click('#jb');pg.wait_for_timeout(300);pls.append(pg)
    for n in ['Alpha','Bravo','Charlie']:join(n)
    A,B,C=pls;ids={t['name']:t['id'] for t in DB['teams']}
    host.evaluate("(a)=>rpc('host_adjust',{...hk(),p_kind:'gift',p_from:null,p_to:a[0],p_pts:a[1],p_qkey:'0-5'})",[ids['Alpha'],20])
    host.evaluate("(a)=>rpc('host_adjust',{...hk(),p_kind:'gift',p_from:null,p_to:a[0],p_pts:a[1],p_qkey:'0-5'})",[ids['Bravo'],10])
    with ctx.expect_page() as pop:host.evaluate("toggleOBS()")
    obs=pop.value;obs.set_viewport_size({'width':1280,'height':720})
    ost=lambda:obs.inner_text('#stage').replace('\n',' | ')
    totals=lambda:{t['name']:tot(t['id']) for t in DB['teams']}
    lab=lambda:host.evaluate("nextLabel(quiz.rounds[roundIndex])")
    def snap(why):
        host.wait_for_timeout(1700);A.wait_for_timeout(1300)
        print(f"{why:26} step {host.evaluate('homeStep()')} next='{lab()}' | OBS: {ost()[:34]:34} | phone: {A.inner_text('.main').replace(chr(10),' | ')[:36]:36} | server {DB['rooms'][code]['state']:8} | {totals()}",flush=True)
    host.evaluate("openRound(0);openQ(0)");host.wait_for_timeout(1700)
    print('undo button on arrival (step 0):',host.locator('text=UNDO STEP').count())
    host.evaluate("nextQ()");snap('1 show keypad')
    host.evaluate("nextQ()");A.click('.k[data-l="Z"]');B.click('.k[data-l="Z"]');C.click('.k[data-l="C"]');snap('2 show question + answers')
    host.evaluate("nextQ()");snap('3 show answer (scored)')
    host.evaluate("nextQ()");snap('4 show results')
    host.evaluate("nextQ()");snap('5 show breakdown')
    print('--- UNDO STEP (button, then the U key) ---')
    host.click('text=UNDO STEP');snap('undo -> results')
    host.click('text=UNDO STEP');snap('undo -> answer shown')
    host.keyboard.press('u');snap('undo (U key) -> unscored')
    host.click('text=UNDO STEP');snap('undo -> question hidden')
    host.click('text=UNDO STEP');snap('undo -> keypad hidden')
    print('undo button at step 0:',host.locator('text=UNDO STEP').count())
    print('--- going forward again ---')
    for w in ['show keypad','show question','show answer (re-scored)']:
        host.evaluate("nextQ()");snap(w)
    print('errors',errs)
