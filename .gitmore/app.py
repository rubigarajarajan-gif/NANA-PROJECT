# nana — emergency companion
# built this after my grandmother waited 4 hours in the ER
# and nobody came to tell us anything.
#
# v2 — added ambulance "incoming" system.
# paramedic enters vitals at the accident scene.
# nana finds the nearest hospital with the right beds,
# alerts them, pre-assigns everything.
# by the time the ambulance arrives — the team is ready.
#
# run:  pip install flask   then   python app.py
# open: http://localhost:5000

from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime, timedelta
import threading, random, math, time

app = Flask(__name__)

# in-memory store
patients = []
beds     = []
meds     = []
alerts   = []
wait_log = []
incoming = []   # ambulances en route

_id_counter = [0]
def next_id():
    _id_counter[0] += 1
    return _id_counter[0]


# ─────────────────────────────────────────────────────
# HOSPITALS
# five hospitals around the city with specialties
# ─────────────────────────────────────────────────────

HOSPITALS = [
    {"id":1,"name":"City General Hospital",      "short":"City General",
     "lat":12.9716,"lng":77.5946,
     "specialties":["Trauma","Cardiac","Neurology","General"],"color":"#e07b54"},
    {"id":2,"name":"St. Mary's Medical Centre",  "short":"St. Mary's",
     "lat":12.9850,"lng":77.6101,
     "specialties":["Cardiac","Pediatric","General"],          "color":"#6b8c6b"},
    {"id":3,"name":"Apollo Emergency",           "short":"Apollo",
     "lat":12.9580,"lng":77.6412,
     "specialties":["Trauma","Burns","Orthopedic","General"],  "color":"#5b8db8"},
    {"id":4,"name":"Narayana Cardiac Institute", "short":"Narayana",
     "lat":12.9900,"lng":77.5710,
     "specialties":["Cardiac","Neurology","ICU"],              "color":"#9b7bb8"},
    {"id":5,"name":"Rainbow Children's Hospital","short":"Rainbow",
     "lat":12.9650,"lng":77.5500,
     "specialties":["Pediatric","General"],                    "color":"#c9a227"},
]

COMPLAINT_SPECIALTY = {
    "heart":"Cardiac","chest":"Cardiac","cardiac":"Cardiac",
    "stroke":"Neurology","brain":"Neurology","head":"Neurology",
    "child":"Pediatric","baby":"Pediatric","infant":"Pediatric",
    "burn":"Burns","fire":"Burns",
    "bone":"Orthopedic","fracture":"Orthopedic","broken":"Orthopedic",
    "trauma":"Trauma","accident":"Trauma","crash":"Trauma","stab":"Trauma",
}

def haversine(la1,lo1,la2,lo2):
    R=6371; dlat=math.radians(la2-la1); dlng=math.radians(lo2-lo1)
    a=math.sin(dlat/2)**2+math.cos(math.radians(la1))*math.cos(math.radians(la2))*math.sin(dlng/2)**2
    return R*2*math.asin(math.sqrt(a))

def find_best_hospital(lat, lng, complaint, age):
    c = complaint.lower()
    spec = next((v for k,v in COMPLAINT_SPECIALTY.items() if k in c), "General")
    if age <= 12: spec = "Pediatric"

    results = []
    for h in HOSPITALS:
        dist = haversine(lat, lng, h["lat"], h["lng"])
        eta  = max(3, int((dist/40)*60))
        free = random.randint(1,8)
        sc   = 100 - dist*3
        if spec in h["specialties"]: sc += 30
        elif "General" in h["specialties"]: sc += 5
        sc += 0 if free==0 else (-15 if free<=2 else free*2)
        results.append({**h,"distance_km":round(dist,1),"eta_mins":eta,
                        "free_beds":free,"needed_specialty":spec,
                        "has_specialty":spec in h["specialties"],"match_score":round(sc,1)})
    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results


# ─────────────────────────────────────────────────────
# TRIAGE ENGINE
# ─────────────────────────────────────────────────────

def triage_score(age, hr, spo2, pain, bp, rr, temp, gcs, complaint=""):
    score=0; flags=[]; dx=[]; c=complaint.lower()

    if age>=75:   score+=18; flags.append("elderly — extra care")
    elif age>=60: score+=10
    elif age<=4:  score+=14; flags.append("pediatric")

    si=hr/max(bp,1)
    if si>1.0:    score+=35; flags.append("shock index > 1 ⚠")
    elif hr>130:  score+=25; flags.append("severe tachycardia")
    elif hr>110:  score+=15
    elif hr>100:  score+=8
    elif hr<50:   score+=20; flags.append("bradycardia")

    if spo2<85:   score+=40; flags.append("critical oxygen level")
    elif spo2<90: score+=28; flags.append("low oxygen")
    elif spo2<94: score+=12

    if bp<90:     score+=25; flags.append("hypotension")
    elif bp>180:  score+=14; flags.append("hypertensive crisis")

    if rr>30 or rr<8: score+=18; flags.append("breathing concern")
    elif rr>24:        score+=9

    if temp>40.0 or temp<35: score+=14; flags.append("dangerous temp")
    elif temp>38.5:           score+=5

    if gcs<=8:    score+=35; flags.append("unconscious / airway risk")
    elif gcs<=12: score+=18; flags.append("confused / altered")
    elif gcs<15:  score+=7

    if pain>=9:   score+=18; flags.append("severe pain")
    elif pain>=7: score+=10
    elif pain>=5: score+=4

    for kw,pts in {"chest pain":22,"can't breathe":25,"stroke":28,"seizure":22,
                   "unconscious":30,"bleeding":18,"overdose":25,"heart attack":30,
                   "trauma":18,"accident":18,"crash":20}.items():
        if kw in c: score+=pts; break

    if temp>38.3 and hr>90 and rr>20:
        score+=14; flags.append("possible sepsis — needs labs"); dx.append("Sepsis workup")
    if "chest" in c:   dx.append("Rule out ACS / PE")
    if "stroke" in c:  dx.append("Code Stroke protocol")
    if "accident" in c or "trauma" in c or "crash" in c:
        dx.append("Trauma series — CT + FAST scan")

    score=min(score,100)
    if   score>=80: return score,"critical","#cc3333","right now",flags,dx
    elif score>=58: return score,"urgent",  "#e07030","< 15 min", flags,dx
    elif score>=35: return score,"moderate","#c9a227","< 45 min", flags,dx
    else:           return score,"stable",  "#5a8a5a","< 2 hrs",  flags,dx


def survival_window(score, age):
    if   score>=80: base,loss=89,2.2
    elif score>=58: base,loss=95,0.9
    elif score>=35: base,loss=98,0.3
    else:           base,loss=99,0.05
    base -= max(0,(age-55)*0.25)
    return {"now":round(max(base,5),1),"10min":round(max(base-loss*10,5),1),
            "30min":round(max(base-loss*30,5),1),"60min":round(max(base-loss*60,5),1),
            "loss_rate":loss}


def predict_wait(level):
    w=[p for p in patients if p["status"]=="waiting"]
    base={"critical":5,"urgent":18,"moderate":40,"stable":75}.get(level,40)
    base+=sum(1 for p in w if p["level"]=="critical")*8
    base+=sum(1 for p in w if p["level"]=="urgent")*4
    free=sum(1 for b in beds if b["status"]=="free")
    if free>3: base=int(base*0.7)
    elif free==0: base=int(base*1.5)
    return max(3,base+random.randint(-5,8))


# ─────────────────────────────────────────────────────
# BEDS
# ─────────────────────────────────────────────────────

WARDS=["Emergency","Cardiac","General A","General B","Pediatric","ICU"]
SPECIALTY_WARD={"Cardiac":"Cardiac","Neurology":"General A","Trauma":"Emergency",
                "Pediatric":"Pediatric","Burns":"General B","Orthopedic":"General B",
                "ICU":"ICU","General":"General A"}

def init_beds():
    for ward in WARDS:
        count=6 if ward=="Emergency" else 4 if ward=="ICU" else 8
        for i in range(1,count+1):
            beds.append({"id":next_id(),"ward":ward,"number":f"{ward[0]}{i}",
                         "status":random.choice(["free","free","occupied","occupied","cleaning"]),
                         "patient":None,"reserved_for":None})

def find_free_bed(specialty="General"):
    pw=SPECIALTY_WARD.get(specialty,"General A")
    for b in beds:
        if b["ward"]==pw and b["status"]=="free" and not b["reserved_for"]: return b
    for b in beds:
        if b["status"]=="free" and not b["reserved_for"]: return b
    return None


# ─────────────────────────────────────────────────────
# MEDS
# ─────────────────────────────────────────────────────

def check_med_alerts():
    now=datetime.now(); triggered=[]
    for m in meds:
        if m.get("next_dose"):
            nd=datetime.fromisoformat(m["next_dose"])
            mins=(nd-now).total_seconds()/60
            if mins<=0:
                triggered.append(f"💊 {m['patient_name']} overdue — {m['medicine']}")
                m["next_dose"]=(now+timedelta(hours=m["interval_hrs"])).isoformat()
            elif mins<=15:
                triggered.append(f"⏰ {m['patient_name']} needs {m['medicine']} in {int(mins)} min")
    return triggered


# ─────────────────────────────────────────────────────
# CORE
# ─────────────────────────────────────────────────────

def _register_patient(d, source="walk-in", ambulance_id=None):
    score,level,color,wl,flags,dx=triage_score(
        d["age"],d["hr"],d["spo2"],d["pain"],
        d["bp"],d["rr"],d["temp"],d["gcs"],d.get("complaint",""))
    arrival=d.get("arrival_dt",datetime.now())
    if isinstance(arrival,str): arrival=datetime.fromisoformat(arrival)
    p={"id":next_id(),"name":d["name"],"age":d["age"],"complaint":d.get("complaint",""),
       "hr":d["hr"],"spo2":d["spo2"],"bp":d["bp"],"rr":d["rr"],
       "temp":d["temp"],"gcs":d["gcs"],"pain":d["pain"],
       "score":score,"level":level,"color":color,"wait_label":wl,
       "flags":flags,"dx":dx,"survival":survival_window(score,d["age"]),
       "wait_mins":predict_wait(level),"status":"waiting",
       "bay":None,"doctor":None,"arrival":arrival.strftime("%H:%M"),
       "arrival_dt":arrival.isoformat(),"trend":"stable","queue_pos":0,
       "waited_mins":0,"source":source,"ambulance_id":ambulance_id}
    patients.append(p); _resort()
    tag="🚑 AMBULANCE" if source=="ambulance" else "arrived"
    _push_alert(f"{p['name']} {tag} — {level.upper()}",level)
    return p

def _resort():
    patients.sort(key=lambda x:x["score"],reverse=True)
    pos=1
    for p in patients:
        arr=datetime.fromisoformat(p["arrival_dt"])
        p["waited_mins"]=int((datetime.now()-arr).total_seconds()/60)
        if p["status"]=="waiting": p["queue_pos"]=pos; pos+=1
        else: p["queue_pos"]=999

def _push_alert(msg,level="info"):
    alerts.insert(0,{"time":datetime.now().strftime("%H:%M"),"msg":msg,"level":level})
    del alerts[40:]


# ─────────────────────────────────────────────────────
# SEED
# ─────────────────────────────────────────────────────

def seed_demo():
    for d in [
        dict(name="Margaret T.", age=74,hr=118,spo2=91,pain=8,bp=88, rr=24,temp=37.2,gcs=14,complaint="chest pain, left arm hurts"),
        dict(name="little Arjun",age=5, hr=140,spo2=96,pain=5,bp=90, rr=28,temp=40.1,gcs=14,complaint="high fever, won't stop crying"),
        dict(name="David K.",    age=52,hr=88, spo2=98,pain=6,bp=138,rr=16,temp=37.1,gcs=15,complaint="bad back pain since yesterday"),
        dict(name="Priya S.",    age=28,hr=126,spo2=89,pain=6,bp=112,rr=30,temp=37.0,gcs=14,complaint="can't breathe, asthma attack"),
        dict(name="Omar H.",     age=45,hr=110,spo2=95,pain=4,bp=96, rr=26,temp=39.9,gcs=13,complaint="fever, confusion, chills"),
        dict(name="Rose L.",     age=81,hr=92, spo2=93,pain=3,bp=162,rr=19,temp=36.8,gcs=15,complaint="dizzy, headache, blurry vision"),
    ]:
        d["arrival_dt"]=datetime.now()-timedelta(minutes=random.randint(5,90))
        _register_patient(d)

    meds.extend([
        {"id":next_id(),"patient_name":"Margaret T.","medicine":"Aspirin 100mg",
         "interval_hrs":24,"next_dose":(datetime.now()+timedelta(minutes=8)).isoformat(),"note":"with food"},
        {"id":next_id(),"patient_name":"Rose L.","medicine":"Metoprolol 50mg",
         "interval_hrs":12,"next_dose":(datetime.now()+timedelta(minutes=2)).isoformat(),"note":"check BP first"},
    ])

    # demo ambulance already en route
    score,level,color,_,flags,dx=triage_score(34,128,88,9,82,28,36.5,10,"road accident, head trauma, bleeding")
    ranked=find_best_hospital(12.9750,77.6100,"road accident head trauma",34)
    bed=find_free_bed("Trauma")
    if bed: bed["reserved_for"]="AMB-04"
    amb={"id":next_id(),"unit":"AMB-04","paramedic":"Raj Kumar",
         "patient_name":"Accident Victim","age":34,"gender":"M",
         "complaint":"road accident, head trauma, bleeding",
         "hr":128,"spo2":88,"bp":82,"rr":28,"temp":36.5,"gcs":10,"pain":9,
         "scene_lat":12.9750,"scene_lng":77.6100,
         "score":score,"level":level,"color":color,"flags":flags,"dx":dx,
         "survival":survival_window(score,34),
         "hospital":ranked[0],"eta_mins":8,"dispatched":datetime.now().isoformat(),
         "status":"en route",
         "pre_assigned_bed":bed["number"] if bed else None,
         "pre_assigned_doc":"Dr. Aisha (Trauma)","hospitals_ranked":ranked}
    incoming.append(amb)
    _push_alert(f"🚑 AMB-04 en route → {ranked[0]['short']} | ETA 8 min","critical")
    _push_alert(f"⚡ Pre-assigned: {amb['pre_assigned_bed']} + Dr. Aisha (Trauma)","urgent")


# ─────────────────────────────────────────────────────
# BACKGROUND THREAD
# ─────────────────────────────────────────────────────

def _background():
    while True:
        time.sleep(9)
        for p in patients:
            if p["status"] not in ("waiting","in care"): continue
            old=p["score"]
            p["hr"]  =max(35,min(210,p["hr"]  +random.gauss(0,2.2)))
            p["spo2"]=max(72,min(100,p["spo2"]+random.gauss(0,0.4)))
            p["bp"]  =max(55,min(240,p["bp"]  +random.gauss(0,2.5)))
            p["rr"]  =max(5, min(55, p["rr"]  +random.gauss(0,0.5)))
            s,lv,col,wl,fl,dx=triage_score(p["age"],p["hr"],p["spo2"],p["pain"],
                                            p["bp"],p["rr"],p["temp"],p["gcs"],p["complaint"])
            p.update({"score":s,"level":lv,"color":col,"wait_label":wl,"flags":fl,"dx":dx,
                      "survival":survival_window(s,p["age"])})
            if lv=="critical" and old<80: _push_alert(f"⚠ {p['name']} escalated to CRITICAL","critical")
            p["trend"]="getting worse" if s>old+6 else ("improving" if s<old-6 else "stable")

        for amb in incoming:
            if amb["status"]=="en route" and amb["eta_mins"]>0:
                amb["eta_mins"]=max(0,amb["eta_mins"]-1)
                if amb["eta_mins"]==3:
                    _push_alert(f"🚑 {amb['unit']} — 3 MIN AWAY — prepare {amb.get('pre_assigned_bed','bay')}","critical")
                if amb["eta_mins"]==0:
                    amb["status"]="arrived"
                    _push_alert(f"🚑 {amb['unit']} ARRIVED — {amb['patient_name']}","critical")

        for m in check_med_alerts(): _push_alert(m,"med")
        _resort()
        wait_log.append({"t":datetime.now().strftime("%H:%M:%S"),
                         "n":sum(1 for p in patients if p["status"]=="waiting")})
        if len(wait_log)>25: wait_log.pop(0)

threading.Thread(target=_background,daemon=True).start()


# ─────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────

@app.route("/")
def home(): return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    _resort()
    bed_stats={"free":sum(1 for b in beds if b["status"]=="free"),
               "occupied":sum(1 for b in beds if b["status"]=="occupied"),
               "cleaning":sum(1 for b in beds if b["status"]=="cleaning"),
               "reserved":sum(1 for b in beds if b["reserved_for"]),"total":len(beds)}
    return render_template("dashboard.html",patients=patients,beds=beds,meds=meds,
        alerts=alerts[:14],med_alerts=check_med_alerts(),bed_stats=bed_stats,
        wait_log=wait_log,wards=WARDS,
        incoming=[a for a in incoming if a["status"]=="en route"])

@app.route("/register",methods=["POST"])
def register():
    d={"name":request.form["name"],"age":int(request.form["age"]),
       "complaint":request.form.get("complaint",""),
       "hr":int(request.form.get("hr",80)),"spo2":int(request.form.get("spo2",98)),
       "pain":int(request.form.get("pain",0)),"bp":int(request.form.get("bp",120)),
       "rr":int(request.form.get("rr",16)),"temp":float(request.form.get("temp",37.0)),
       "gcs":int(request.form.get("gcs",15))}
    _register_patient(d); return redirect(url_for("dashboard"))

@app.route("/treat/<int:pid>")
def treat(pid):
    for p in patients:
        if p["id"]==pid and p["status"]=="waiting":
            free=find_free_bed()
            p["status"]="in care"; p["bay"]=free["number"] if free else "hallway"
            p["doctor"]=random.choice(["Dr. Meera","Dr. James","Dr. Aisha","Dr. Ravi","Dr. Sofia"])
            if free: free["status"]="occupied"; free["patient"]=p["name"]; free["reserved_for"]=None
            _push_alert(f"{p['name']} → {p['bay']} with {p['doctor']}","ok"); _resort(); break
    return redirect(url_for("dashboard"))

@app.route("/discharge/<int:pid>")
def discharge(pid):
    for p in patients:
        if p["id"]==pid:
            p["status"]="discharged"
            for b in beds:
                if b["patient"]==p["name"]: b["status"]="cleaning"; b["patient"]=None
            _push_alert(f"{p['name']} discharged 👋","ok"); _resort(); break
    return redirect(url_for("dashboard"))

@app.route("/add_med",methods=["POST"])
def add_med():
    meds.append({"id":next_id(),"patient_name":request.form["patient_name"],
                 "medicine":request.form["medicine"],
                 "interval_hrs":int(request.form.get("interval_hrs",8)),
                 "next_dose":(datetime.now()+timedelta(hours=int(request.form.get("interval_hrs",8)))).isoformat(),
                 "note":request.form.get("note","")})
    return redirect(url_for("dashboard"))


# ── AMBULANCE ROUTES ──────────────────────────────────

@app.route("/ambulance")
def ambulance_page():
    return render_template("ambulance.html")

@app.route("/ambulance/dispatch",methods=["POST"])
def ambulance_dispatch():
    d={"unit":request.form.get("unit","AMB-??"),
       "paramedic":request.form.get("paramedic",""),
       "patient_name":request.form.get("patient_name","Unknown"),
       "age":int(request.form.get("age",30)),
       "gender":request.form.get("gender","Unknown"),
       "complaint":request.form.get("complaint","trauma"),
       "hr":int(request.form.get("hr",80)),"spo2":int(request.form.get("spo2",98)),
       "bp":int(request.form.get("bp",120)),"rr":int(request.form.get("rr",16)),
       "temp":float(request.form.get("temp",37.0)),"gcs":int(request.form.get("gcs",15)),
       "pain":int(request.form.get("pain",0)),
       "scene_lat":float(request.form.get("scene_lat",12.9750)),
       "scene_lng":float(request.form.get("scene_lng",77.6100))}

    score,level,color,_,flags,dx=triage_score(
        d["age"],d["hr"],d["spo2"],d["pain"],d["bp"],d["rr"],d["temp"],d["gcs"],d["complaint"])
    ranked=find_best_hospital(d["scene_lat"],d["scene_lng"],d["complaint"],d["age"])
    best=ranked[0]
    bed=find_free_bed(best["needed_specialty"])
    if bed: bed["reserved_for"]=d["unit"]
    pre_doc=random.choice(["Dr. Meera","Dr. James","Dr. Aisha","Dr. Ravi","Dr. Sofia"])+f" ({best['needed_specialty']})"

    amb={"id":next_id(),"unit":d["unit"],"paramedic":d["paramedic"],
         "patient_name":d["patient_name"],"age":d["age"],"gender":d["gender"],
         "complaint":d["complaint"],"hr":d["hr"],"spo2":d["spo2"],"bp":d["bp"],
         "rr":d["rr"],"temp":d["temp"],"gcs":d["gcs"],"pain":d["pain"],
         "scene_lat":d["scene_lat"],"scene_lng":d["scene_lng"],
         "score":score,"level":level,"color":color,"flags":flags,"dx":dx,
         "survival":survival_window(score,d["age"]),"hospital":best,
         "eta_mins":best["eta_mins"],"dispatched":datetime.now().isoformat(),
         "status":"en route","pre_assigned_bed":bed["number"] if bed else None,
         "pre_assigned_doc":pre_doc,"hospitals_ranked":ranked}
    incoming.append(amb)
    _push_alert(f"🚑 {d['unit']} → {best['short']} | {d['patient_name']} | {level.upper()} | ETA {best['eta_mins']} min","critical")
    _push_alert(f"⚡ Pre-assigned: {amb['pre_assigned_bed'] or 'TBD'} + {pre_doc}","urgent")
    return render_template("dispatch_result.html",amb=amb,ranked=ranked)

@app.route("/ambulance/arrived/<int:amb_id>")
def ambulance_arrived(amb_id):
    for amb in incoming:
        if amb["id"]==amb_id and amb["status"]=="en route":
            amb["status"]="arrived"
            p=_register_patient({"name":amb["patient_name"],"age":amb["age"],
                "complaint":amb["complaint"],"hr":amb["hr"],"spo2":amb["spo2"],
                "bp":amb["bp"],"rr":amb["rr"],"temp":amb["temp"],
                "gcs":amb["gcs"],"pain":amb["pain"],"arrival_dt":datetime.now()},
                source="ambulance",ambulance_id=amb_id)
            if amb["pre_assigned_bed"]:
                for b in beds:
                    if b["number"]==amb["pre_assigned_bed"]:
                        b["status"]="occupied"; b["patient"]=p["name"]; b["reserved_for"]=None; break
                p["status"]="in care"; p["bay"]=amb["pre_assigned_bed"]; p["doctor"]=amb["pre_assigned_doc"]
                _push_alert(f"✅ {p['name']} in {p['bay']} — team was ready","ok")
            _resort(); break
    return redirect(url_for("dashboard"))


# ── API ────────────────────────────────────────────────

@app.route("/api/live")
def api_live():
    _resort()
    safe_p=[{k:v for k,v in p.items() if k!="arrival_dt"} for p in patients]
    active=[a for a in incoming if a["status"]=="en route"]
    return jsonify({"patients":safe_p,"alerts":alerts[:14],"wait_log":wait_log,
        "bed_free":sum(1 for b in beds if b["status"]=="free"),
        "med_alerts":check_med_alerts(),"incoming":active,
        "stats":{"critical":sum(1 for p in patients if p["level"]=="critical" and p["status"]=="waiting"),
                 "waiting":sum(1 for p in patients if p["status"]=="waiting"),
                 "in_care":sum(1 for p in patients if p["status"]=="in care"),
                 "incoming":len(active)}})

@app.route("/api/predict_wait")
def api_predict():
    spo2=int(request.args.get("spo2",98)); hr=int(request.args.get("hr",80))
    pain=int(request.args.get("pain",0));  age=int(request.args.get("age",30))
    bp=int(request.args.get("bp",120))
    score,level,*_=triage_score(age,hr,spo2,pain,bp,16,37.0,15)
    wait=predict_wait(level)
    return jsonify({"level":level,"score":score,"wait_mins":wait,
                    "message":f"Based on current ER load, estimated wait is about {wait} minutes."})


# ─────────────────────────────────────────────────────
init_beds()
seed_demo()

if __name__=="__main__":
    print("\n  nana — emergency companion  v2")
    print("  ┌──────────────────────────────────┐")
    print("  │  ER Dashboard  → /dashboard      │")
    print("  │  Paramedic App → /ambulance      │")
    print("  │  Home          → /               │")
    print("  └──────────────────────────────────┘")
    print("  http://localhost:5000\n")
    app.run(debug=True,port=5000)
