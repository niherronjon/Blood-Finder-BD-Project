import requests as R, subprocess, random, time, statistics as st
from concurrent.futures import ThreadPoolExecutor as P
B="http://localhost/bf/api/"; random.seed(42)
G=['A+','A-','B+','B-','AB+','AB-','O+','O-']; D=['Dhaka','Chittagong','Sylhet','Rajshahi','Khulna','Barisal','Rangpur','Mymensingh']
def sql(s): subprocess.run(["mysql","bloodfinder_bd"],input=s.encode(),check=True)
def pct(x,p): return sorted(x)[int(p*(len(x)-1))]
def call(_):
    t=time.perf_counter()
    try: ok=R.get(B+"donors.php",params={"action":"search","blood_group":random.choice(G),"district":random.choice(D),"available":1},timeout=30).json()['success']
    except Exception: ok=False
    return (time.perf_counter()-t)*1000,ok
def load(n):
    sql("delete from users where email like 's%@syn.test';")
    rows=[f"('S{i}','s{i}@syn.test','x','{random.choice(G)}','donor','{random.choice(D)}',{int(random.random()<0.8)},{random.randint(0,10)},'active')" for i in range(n)]
    for k in range(0,n,5000): sql("insert into users(name,email,password,blood_group,user_type,district,availability,donation_count,status) values "+",".join(rows[k:k+5000])+";")
    sql("analyze table users;")
def run(c,N):
    t=time.perf_counter()
    with P(c) as p: r=list(p.map(call,range(N)))
    w=time.perf_counter()-t; l=[a for a,_ in r]
    return f"med={st.median(l):.1f} p95={pct(l,.95):.1f} rps={N/w:.0f} fail={sum(not o for _,o in r)}/{N}"
for n in (1000,10000,100000):
    load(n); run(1,30); print("size",n,run(1,500),flush=True)
for c in (10,50,100,250,500): print("conc",c,run(c,3000),flush=True)
# request creation with notification fan-out
for n in (1000,10000,100000):
    load(n); s=R.Session(); s.post(B+"auth.php?action=login",json={"email":"donor@bloodfinder.bd","password":"donor123"}); l=[]
    for i in range(10):
        sql("delete from notifications;"); t=time.perf_counter()
        s.post(B+"requests.php?action=create",json={"patientName":"P","bloodGroup":"O+","units":1,"urgency":"Emergency","hospital":"H","district":"Dhaka","contactPerson":"C","contactPhone":"01912345678"},timeout=120); l.append((time.perf_counter()-t)*1000)
    k=subprocess.check_output(["mysql","-N","bloodfinder_bd","-e","select count(*) from notifications"]).decode().strip()
    print("fanout",n,k,f"med={st.median(l):.0f} max={max(l):.0f}",flush=True)
