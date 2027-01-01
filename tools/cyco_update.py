import json,re,sys,os,datetime as d
# usage: python3 cyco_update.py existing.json new.json memberids.json outdir
E,N,M,O=sys.argv[1:5]
ev=json.load(open(E))['values'];nv=json.load(open(N))['values'];site=json.load(open(M))
C={'vijayawada':('Vijayawada','VJA'),'hyderabad':('Hyderabad','HYD'),'guntur':('Guntur','GNT')}
assert len(ev[0])>21 and ev[0][21].strip().upper()=='MEMBER ID' and nv[0][16].strip().upper()=='MEMBER ID','columns moved'
g=lambda r,i:str(r[i]).strip() if i<len(r) else ''
norm=lambda s:re.sub(r'\W','',s.lower())
nice=lambda s:' '.join(w.capitalize() if w.isupper() or w.islower() else w for w in s.split())
rows=[]
for src,vals,idc,ch in (('E',ev,21,14),('N',nv,16,12)):
    for k,r in enumerate(vals[1:],2):
        if not any(str(x).strip() for x in r):continue
        c=next((C[x] for x in C if x in g(r,3).lower()),None)
        rows.append(dict(src=src,row=k,city=c,name=nice(g(r,4)),fa=norm(g(r,5)),ph=re.sub(r'\D','',g(r,8))[-10:],id=g(r,idc).upper(),dob=g(r,7),yes=g(r,ch).lower().startswith('yes'),appr=g(r,15).lower() if src=='N' else '',kind=g(r,2).lower() if src=='E' else ''))
used={x[0] for x in site}|{r['id'] for r in rows if r['id']}
byph={r['ph']:r['id'] for r in rows if r['id']}
byname={(r['city'],norm(r['name']),r['fa']):r['id'] for r in rows if r['id']}
top={p:max([int(i[4:]) for i in used if re.fullmatch(p+r'-\d{3,}',i)] or [2]) for _,p in C.values()}
writes=[];new=[];skipped=[]
for r in rows:
    if r['id']:continue
    tag=('existing' if r['src']=='E' else 'new')+f" sheet row {r['row']}"
    if r['src']=='N' and not r['appr'].startswith('approved'):skipped.append(tag+': waiting for founder approval');continue
    if r['src']=='E' and not r['kind'].startswith('yes'):skipped.append(tag+': not marked as an existing member');continue
    if not r['city'] or len(r['ph'])<10 or not r['name']:skipped.append(tag+': city, name or number missing');continue
    dup=byph.get(r['ph']) or byname.get((r['city'],norm(r['name']),r['fa']))
    if dup:skipped.append(tag+f': looks like a repeat of {dup}');continue
    p=r['city'][1];top[p]+=1;r['id']=f'{p}-{top[p]:03d}'
    byph[r['ph']]=r['id'];byname[(r['city'],norm(r['name']),r['fa'])]=r['id'];new.append([r['id'],r['name']])
    writes.append({'sheet':'existing' if r['src']=='E' else 'new','range':f"'Form Responses 1'!{'V' if r['src']=='E' else 'Q'}{r['row']}",'values':[[r['id']]]})
have={x[0] for x in site}
for r in rows:
    if r['id'] and r['city'] and re.fullmatch(r'(VJA|HYD|GNT)-\d{3,}',r['id']) and r['id'] not in have:
        site.append([r['id'],r['name'],r['city'][0],r['ph'][-4:]]);have.add(r['id'])
order={'VJA':0,'HYD':1,'GNT':2};site.sort(key=lambda x:(order[x[0][:3]],int(x[0][4:])))
u={}
for r in rows:
    if r['src']=='N' and 'reject' in r['appr']:continue
    if r['ph'] and r['city']:u[r['ph']]=(r['city'][0],r['yes'])
now=d.datetime.now(d.timezone(d.timedelta(hours=5.5)))
mk=lambda v,f:{'total':len(v),'cities':{c:v.count(c) for c in('Vijayawada','Hyderabad','Guntur')},'updated':now.strftime(f)}
reg=mk([c for c,_ in u.values()],'%Y-%m-%d %H:%M');ch=mk([c for c,y in u.values() if y],'%Y-%m-%d')
# birthdays.json: day and month only (never the year), for this month and the next 10 days.
# A birth year of 2015 or later is a form-filling mistake, so that member is left out until it is corrected.
days={(now+d.timedelta(k)).strftime('%m-%d') for k in range(11)}|{now.strftime('%m-')+f'{k:02d}' for k in range(1,32)}
pf=os.path.join(os.path.dirname(os.path.abspath(__file__)),'bday_photos.json');pics=json.load(open(pf)) if os.path.exists(pf) else {}
info={x[0]:x for x in site};bd={};baddob=[]
for r in rows:
    m=re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})',r['dob'])
    if r['id'] not in info:continue
    if not m or int(m[3])>=2015 or not(1<=int(m[1])<=12 and 1<=int(m[2])<=31):baddob.append(r['id']);continue
    md=f'{int(m[1]):02d}-{int(m[2]):02d}'
    if md in days:x=info[r['id']];bd[x[0]]=[x[0],x[1],x[2],md]+([pics[x[0]]] if x[0] in pics else [])
bdays=sorted(bd.values(),key=lambda x:(x[3],x[0]))
w=lambda f,x,**k:json.dump(x,open(f'{O}/{f}','w'),ensure_ascii=False,**k)
w('memberids.json',site,separators=(',',':'));w('birthdays.json',bdays,separators=(',',':'));w('reg.json',reg);w('ch365.json',ch);w('writes.json',writes)
print(json.dumps({'reg':reg,'ch365':ch,'new_ids':new,'skipped':skipped,'writes':writes,'ids_on_site':len(site),'birthdays_listed':len(bdays),'birth_date_to_correct':sorted(set(baddob))},ensure_ascii=False,indent=1))
