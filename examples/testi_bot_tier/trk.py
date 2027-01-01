import sys,json,os
sys.path.insert(0,r'C:\Users\you\Documents\ETLegacy\_aimtools')
import demoparse as dp
F=r'C:\Users\you\Documents\ETLegacy\_fragmovie'; D=r'C:\Users\you\Documents\ETLegacy\legacy\demos'
k,n=map(int,sys.argv[1].split('/'))
man=json.load(open(F+'/clips/_rawman.json',encoding='utf-8')); cut=json.load(open(F+'/cut_v1.json',encoding='utf-8'))
for i,m in enumerate(man):
    if i%n!=k: continue
    out=F+'/clips/_trk_%s_%d.json'%(m['id'],m['t0'])
    if os.path.exists(out): continue
    c=next(c for c in cut if c['t0']==m['t0'] and c['id']==m['id']); base=os.path.basename(c['demo'].replace('\\','/')); p=os.path.join(D,base[:7],base)
    if not os.path.exists(p): print('NOFILE',m['id'],p); continue
    a,b=m['S0']-500,m['t1']+3500; T=[];O=[];A=[]
    def cb(t,ps,ents,cs,me):
        if a<=t<=b: T.append(t);O.append([round(ps['origin[%d]'%j],1) for j in range(3)]);A.append([round(ps['viewangles[0]'],2),round(ps['viewangles[1]'],2)])
        if t>b: raise StopIteration
    try: dp.parse(p,cb)
    except StopIteration: pass
    json.dump({'id':m['id'],'t0':m['t0'],'demo':base[:7]+'/'+base.replace('.dm_84',''),'T':T,'O':O,'A':A},open(out,'w')); print('ok',m['id'],len(T),flush=True)
