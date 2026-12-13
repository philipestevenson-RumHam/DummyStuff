import json,time,uuid
DB={'rooms':{},'teams':[],'answers':[],'adj':[]}
now=time.time
def tot(tid):return sum(x['pts'] for x in DB['answers'] if x['team']==tid)+sum(j['delta'] for j in DB['adj'] if j['team']==tid)
def rpc(fn,a):
    code=(a.get('p_room') or a.get('p_code') or '').strip().upper();R=DB['rooms']
    def chk():
        r=R.get(code)
        if not r or r['hk']!=a.get('p_key'):raise Exception('Bad room code or host key')
        return r
    if fn=='create_room':
        R.setdefault(code,{'hk':a['p_key'],'state':'idle','qkey':None,'qshow':True,'kpshow':True,'correct':[],'done':[],'voided':[],'pts':5,'b':[3,2,1],'fast':False,'pen_kind':'none','pen':0,'opened':None,'qtext':None,'atext':None,'qtype':'letter','qopts':None,'timer':{'state':'idle','left':0,'end':None}});chk();return None
    if fn=='open_question':
        r=chk();c=[x.upper() for x in a['p_correct']]
        if r['qkey']==a['p_qkey'] and r['state']!='idle':
            r.update(correct=c,qtext=a.get('p_question'),atext=a.get('p_answer'),fast=a.get('p_fast',False),pen_kind=a.get('p_evil_kind','none'),pen=a.get('p_penalty',0));return None
        r.update(qkey=a['p_qkey'],correct=c,qtext=a.get('p_question'),atext=a.get('p_answer'),fast=a.get('p_fast',False),pen_kind=a.get('p_evil_kind','none'),pen=a.get('p_penalty',0),pts=a.get('p_points',5),b=[a.get('p_b1',3),a.get('p_b2',2),a.get('p_b3',1)],timer={'state':'idle','left':0,'end':None})
        done=a['p_qkey'] in r['done'];r['qshow']=done;r['kpshow']=done;r['state']='revealed' if done else 'open'
        if not done:r['opened']=now()
        return None
    if fn=='set_state':
        r=chk()
        if a['p_state']=='idle':r['state']='idle'
        elif a['p_state']=='closed' and r['state']=='open':r['state']='closed'
        elif a['p_state']=='open' and r['state']=='closed' and r['qkey'] not in r['done']:r['state']='open'
        return None
    if fn=='set_qshow':chk()['qshow']=bool(a['p_show']);return None
    if fn=='set_kpshow':chk()['kpshow']=bool(a['p_show']);return None
    if fn=='set_timer':
        r=chk();r['timer']={'state':a['p_state'],'left':a['p_left'],'end':now()+a['p_left']/1000 if a['p_state']=='run' else None};return None
    if fn=='set_phase':chk()['phase']=a['p_phase'];return None
    if fn=='join_team':
        if code not in R:raise Exception('Room not found')
        t={'id':str(uuid.uuid4()),'secret':str(uuid.uuid4()),'room':code,'name':a['p_name'][:24],'seen':now()};DB['teams'].append(t);return {'id':t['id'],'secret':t['secret'],'name':t['name']}
    if fn=='host_adjust':
        chk();DB['adj'].append({'team':a['p_to'],'delta':a['p_pts'],'kind':a['p_kind'],'q':a.get('p_qkey')});return None
    if fn=='submit_answer':
        r=R[code];tm=[t for t in DB['teams'] if t['id']==a['p_team'] and t['secret']==a['p_secret']]
        if not tm:raise Exception('You are not in this room')
        if r['state']=='open' and not r['kpshow']:raise Exception('The keypad is not open yet')
        if any(x for x in DB['answers'] if x['room']==code and x['q']==r['qkey'] and x['team']==a['p_team']):return {'ok':False,'locked':True}
        if r['state']!='open':raise Exception('Answers are closed')
        DB['answers'].append({'room':code,'q':r['qkey'],'team':a['p_team'],'l':a['p_letter'].upper()[:1],'t':now(),'op':r['opened'],'ok':None,'bonus':0,'pts':0});return {'ok':True}
    if fn=='reveal_question':
        r=chk();DB['adj']=[j for j in DB['adj'] if not(j.get('kind')=='fasttrack' and j['q']==r['qkey'])]
        DB['answers']=[x for x in DB['answers'] if not(x['room']==code and x['q']==r['qkey'] and x.get('blank'))]
        ans=[x for x in DB['answers'] if x['room']==code and x['q']==r['qkey']]
        for x in ans:x['ok']=x['l'] in r['correct'];x['bonus']=0;x['pts']=0
        okl=sorted([x for x in ans if x['ok']],key=lambda x:x['t'])
        for i,x in enumerate(okl):
            bb=r['b'][i] if i<3 else 0;x['bonus']=bb;x['pts']=r['pts']+bb
        if r['pen_kind'] in('evil','really') and r['pen']>0:
            for x in ans:
                if not x['ok']:x['pts']=-r['pen']
            if r['pen_kind']=='really':
                for t in DB['teams']:
                    if t['room']==code and not any(x['team']==t['id'] for x in ans):DB['answers'].append({'room':code,'q':r['qkey'],'team':t['id'],'l':'','t':now(),'ok':False,'bonus':0,'pts':-r['pen'],'blank':True})
        if r['fast'] and len(okl)==1:
            ct=okl[0]['team'];others=[tot(t['id']) for t in DB['teams'] if t['room']==code and t['id']!=ct]
            if others and tot(ct)<max(others):DB['adj'].append({'team':ct,'delta':max(others)+1-tot(ct),'kind':'fasttrack','q':r['qkey']})
        r['qshow']=True;r['kpshow']=True;r['state']='revealed'
        if r['qkey'] not in r['done']:r['done'].append(r['qkey'])
        return None
    if fn=='unreveal_question':
        r=chk()
        for x in DB['answers']:
            if x['room']==code and x['q']==r['qkey']:x['ok']=None;x['bonus']=0;x['pts']=0
        DB['answers']=[x for x in DB['answers'] if not(x['room']==code and x['q']==r['qkey'] and x.get('blank'))]
        DB['adj']=[j for j in DB['adj'] if not(j.get('kind')=='fasttrack' and j['q']==r['qkey'])]
        if r['qkey'] in r['done']:r['done'].remove(r['qkey'])
        r['state']='closed';return None
    if fn=='host_state':
        r=chk();ans=[x for x in DB['answers'] if x['room']==code and x['q']==r['qkey']];ts=[]
        for t in DB['teams']:
            if t['room']!=code:continue
            x=next((x for x in ans if x['team']==t['id']),None)
            ts.append({'id':t['id'],'name':t['name'],'seen':round(now()-t['seen']),'letter':None if (x and x.get('blank')) else (x and x['l']),'ms':x and not x.get('blank') and round((x['t']-x['op'])*1000),'ok':x and x['ok'],'bonus':x['bonus'] if x else 0,'points':x['pts'] if x else 0,'total':tot(t['id'])})
        ft=next(({'name':[t['name'] for t in DB['teams'] if t['id']==j['team']][0],'delta':j['delta'],'after':tot(j['team'])} for j in DB['adj'] if j.get('kind')=='fasttrack' and j['q']==r['qkey']),None)
        return {'state':r['state'],'qkey':r['qkey'],'answered':len([x for x in ans if not x.get('blank')]),'right':sum(1 for x in ans if x['ok']),'lost':sum(1 for x in ans if x['pts']<0),'correct':r['correct'],'teams':ts,'fast':r['fast'],'ft':ft,'locked':False,'interval':False,'interval_left':None,'void':False,'voided':[]}
    if fn=='get_state':
        r=R.get(code)
        if not r:raise Exception('Room not found')
        me=None
        if a.get('p_team'):
            t=[t for t in DB['teams'] if t['id']==a['p_team'] and t['secret']==a['p_secret']]
            if t:
                t[0]['seen']=now();x=next((x for x in DB['answers'] if x['room']==code and x['q']==r['qkey'] and x['team']==a['p_team']),None);rev=r['state']=='revealed';T=tot(a['p_team'])
                me={'valid':True,'letter':x and x['l'],'ms':None,'ok':x and rev and x['ok'],'points':x and rev and x['pts'],'bonus':x and rev and x['bonus'],'total':T,'rank':1+sum(1 for tt in DB['teams'] if tot(tt['id'])>T)}
            else:me={'valid':False}
        act=r['state']!='idle'
        return {'state':r['state'],'qkey':r['qkey'],'q':r['qtext'] if act and r['qshow'] else None,'qhidden':act and not r['qshow'],'kphidden':act and not r['kpshow'],'qtype':r['qtype'] if act else None,'opts':None,'void':False,'interval':False,'phase':'contents','pinfo':None,'fast':True if act and r['fast'] else None,'evil':({'kind':r['pen_kind'],'pts':r['pen']} if act and r['pen_kind']!='none' else None),'ft':None,'correct':r['correct'] if r['state']=='revealed' else None,'me':me,'fastest':None,'timer':{'state':r['timer']['state'],'left':r['timer']['left']}}
    return None
def handler(route):
    req=route.request;H={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'}
    if req.method=='OPTIONS':route.fulfill(status=204,headers=H);return
    fn=req.url.split('/rpc/')[1]
    try:res=rpc(fn,json.loads(req.post_data or '{}'))
    except Exception as e:
        route.fulfill(status=400,headers=H,content_type='application/json',body=json.dumps({'message':str(e)}));return
    route.fulfill(status=200,headers=H,content_type='application/json',body=json.dumps(res))
