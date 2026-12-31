import os, sqlite3, json, secrets, hashlib, time, random, string
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-public-launch")
DB_PATH = os.environ.get("DATABASE_PATH", "warroom.db")
MAX_PLAYERS = 50
MATCH_SECONDS = 30 * 60

UNIT_NAMES = [
("Basic Infantry",2000,"Core territory unit","Reliable general-purpose presence for holding a region."),
("Scout Infantry",5000,"Exploration","Reveals nearby neutral territory information."),
("Veteran Infantry",12000,"Experienced unit","More resilient than basic units in the abstract battle model."),
("Mechanized Infantry",25000,"Mobile ground unit","Moves between connected regions more efficiently."),
("Mountain Infantry",35000,"Rough terrain","Receives a terrain bonus in highland regions."),
("Arctic Infantry",40000,"Cold terrain","Receives a terrain bonus in frozen regions."),
("Desert Infantry",45000,"Dry terrain","Receives a terrain bonus in desert regions."),
("Paratrooper Unit",60000,"Rapid deployment","Can be assigned to a friendly region without a road link."),
("Marine Infantry",75000,"Coastal presence","Receives a bonus in coastal regions."),
("Special Operations Unit",150000,"Specialist team","A flexible, limited-count support unit."),
("Elite Infantry",250000,"Elite presence","A costly, highly capable territory unit."),
("Presidential Guard",400000,"Headquarters defense","Improves the defensive score of your headquarters."),
("Scout Team",3000,"Recon support","Improves information around a selected region."),
("Reconnaissance Team",10000,"Recon support","Highlights nearby region ownership."),
("Surveillance Team",20000,"Information support","Improves the clarity of the strategic map."),
("Radar Unit",40000,"Detection support","Adds a broad detection bonus to your side."),
("Communications Unit",55000,"Coordination","Improves coordination in connected friendly regions."),
("Intelligence Unit",100000,"Information support","Provides a small strategic information bonus."),
("Advanced Recon Unit",200000,"Advanced recon","Improves visibility across several connected regions."),
("Strategic Intelligence Center",500000,"Command support","Provides a team-wide information bonus."),
("Transport Vehicle",10000,"Mobility","Improves movement between connected friendly regions."),
("Scout Vehicle",20000,"Mobility","Adds a modest reconnaissance bonus."),
("Utility Vehicle",30000,"Support","Adds a small regional support bonus."),
("Armored Transport",60000,"Transport","Improves friendly unit movement."),
("Recovery Vehicle",75000,"Recovery","Helps restore regional readiness after a contest."),
("Engineering Vehicle",100000,"Engineering","Improves friendly infrastructure score."),
("Command Vehicle",150000,"Command","Adds a local coordination bonus."),
("Heavy Armored Vehicle",300000,"Ground support","Adds a high abstract regional strength score."),
("Main Battle Vehicle",500000,"Ground support","A costly high-value support unit."),
("Advanced Support Vehicle",750000,"Ground support","Adds a strong regional support score."),
("Recon Aircraft",30000,"Air information","Improves visibility over nearby regions."),
("Transport Aircraft",50000,"Air mobility","Supports rapid friendly redeployment."),
("Patrol Aircraft",75000,"Air information","Adds a broad surveillance bonus."),
("Rescue Helicopter",100000,"Rescue support","Improves recovery and readiness."),
("Transport Helicopter",150000,"Air mobility","Supports rapid redeployment."),
("Advanced Aircraft",300000,"Air support","Adds a high abstract support score."),
("Air Command Unit",500000,"Coordination","Improves coordination across friendly regions."),
("Strategic Air Support",900000,"Strategic support","Adds a large but non-decisive team support score."),
("Patrol Boat",15000,"Coastal support","Improves control in coastal regions."),
("Transport Ship",35000,"Naval mobility","Supports movement between coastal regions."),
("Rescue Ship",50000,"Rescue support","Improves recovery near coastal regions."),
("Reconnaissance Ship",75000,"Naval information","Improves visibility around coastal regions."),
("Support Ship",150000,"Naval support","Adds a regional support score."),
("Command Ship",350000,"Naval command","Improves coordination in coastal regions."),
("Naval Flagship",900000,"Naval support","A major support asset, not a solo victory button."),
("Supply Team",5000,"Logistics","Adds a small supply score."),
("Medical Team",10000,"Recovery","Improves regional readiness."),
("Engineering Team",20000,"Infrastructure","Improves region stability."),
("Supply Depot",35000,"Logistics","Adds a supply bonus to a friendly region."),
("Field Hospital",50000,"Recovery","Improves readiness in nearby friendly regions."),
("Repair Center",75000,"Infrastructure","Helps restore regional readiness."),
("Communications Center",100000,"Coordination","Improves nearby team coordination."),
("Reinforcement Center",200000,"Logistics","Improves scheduled reinforcement value."),
("Military Outpost",350000,"Infrastructure","Adds a defensive regional bonus."),
("Strategic Headquarters",750000,"Command","Improves friendly regional coordination."),
("Alien Guardian",2000000,"Legendary defensive support","A rare fictional guardian that strengthens friendly regions."),
("Extraterrestrial Observer",3500000,"Legendary information support","Improves the team's map awareness."),
("Alien Colossus",6000000,"Legendary regional support","Adds a powerful but limited regional support effect."),
("Celestial Mothership",10000000,"Legendary coordination","Improves coordination across several friendly regions."),
("The Harbinger",15700000,"Legendary strategic support","The strongest legendary unit; still requires a coordinated team."),
("Military Police",15000,"Order and stability","Improves stability in a friendly region."),
("Border Patrol",20000,"Border stability","Improves control along a region boundary."),
("Disaster Response Team",30000,"Recovery support","Helps restore regional readiness."),
("Cyber Defense Team",75000,"Digital support","Adds a defensive information bonus."),
("Electronic Support Team",100000,"Information support","Improves the team's strategic awareness."),
("Mobile Medical Center",150000,"Recovery support","Improves readiness across nearby regions."),
("Advanced Logistics Center",250000,"Logistics","Improves reinforcement efficiency."),
("Regional Command Center",500000,"Command","Improves coordination in a group of regions."),
("National Defense Center",1000000,"Command","Adds a major defensive coordination bonus."),
("International Coordination Center",1500000,"Command","Improves coordination for a large alliance.")
]
UNITS = [{"id":i+1,"name":n,"price":p,"role":r,"hint":h,"legendary":i+1>=56} for i,(n,p,r,h) in enumerate(UNIT_NAMES)]

MAPS = [
"Northstar","Ashen Coast","Verdant Reach","Frostline","Red Basin","Silver Isles","Crownlands","Blue Meridian","Iron Valley","Sunfall","Cloudbreak","Ember March",
"Westwind","Glasswater","Stonewake","Pinewatch","Golden Steppe","Moonlit Bay","Raven Coast","Highland Crown","Driftwood","Stormreach","Sable Plain","Whitecap",
"Longshore","Copper Hills","Mistral","Dawn Peninsula","Blackridge","Greenwater","Eastwatch","Brightwater","Hollow Peak","Windward","Seabright","Amberland",
"Farpoint","Rainshadow","Bluehaven","Kingsfall","Deepwood","Northpass","Redwater","Skyreach","Lowlands","Silverplain","Wildcoast","Sunspire","Mistvale","Evergreen"
]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn: conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, coins INTEGER DEFAULT 25000, xp INTEGER DEFAULT 0, level INTEGER DEFAULT 1, inventory TEXT, achievements TEXT, created REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS rooms (code TEXT PRIMARY KEY, host TEXT, map_name TEXT, status TEXT, created REAL, state TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS coin_transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, amount INTEGER NOT NULL, reason TEXT NOT NULL, created REAL NOT NULL)")
    conn.commit(); conn.close()

def pw_hash(p): return generate_password_hash(p)
def current_user():
    if not session.get("uid"): return None
    return db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
def user_dict(u):
    return {"username":u["username"],"coins":u["coins"],"xp":u["xp"],"level":u["level"],
            "inventory":json.loads(u["inventory"]),"achievements":json.loads(u["achievements"])}
def login_required(fn):
    @wraps(fn)
    def inner(*a,**k):
        if not current_user(): return jsonify(error="Please sign in first."),401
        return fn(*a,**k)
    return inner

def level_for(xp):
    level=1
    while level<100 and xp >= level*level*100: level+=1
    return level

def room_state(row):
    return json.loads(row["state"])

def save_room(code, state):
    db().execute("UPDATE rooms SET state=?, status=? WHERE code=?", (json.dumps(state),state["status"],code)); db().commit()

def make_map(name):
    rng=random.Random(name)
    regions=[]
    for i in range(12):
        regions.append({"id":i,"name":f"{['North','East','South','West'][i%4]} {['Ridge','Harbor','Plain','Vale'][i//3]}",
                        "owner":None,"hq":False,"terrain":rng.choice(["Plains","Highlands","Coast","Forest","Desert"]),
                        "x":round(12+(i%4)*24+rng.randint(-8,8),1),"y":round(17+(i//4)*29+rng.randint(-8,8),1)})
    regions[0]["hq"]=True
    links=[[0,1],[1,2],[2,3],[3,4],[4,5],[5,6],[6,7],[7,8],[8,9],[9,10],[10,11],[11,0],[0,4],[2,6],[4,8],[6,10]]
    return {"name":name,"regions":regions,"links":links}

def new_room(code, host, map_name):
    m=make_map(map_name)
    m["regions"][0]["owner"]=host
    return {"code":code,"host":host,"map":m,"players":[{"username":host,"team":"A","ready":False,"loadout":{},"joined":time.time()}],
            "status":"lobby","started":None,"ends":None,"events":[{"at":time.time(),"text":f"{host} created the room."}],"winner":None}

@app.route("/")
def home(): return render_template("index.html")

@app.route("/health")
def health(): return jsonify(status="ok",service="WARROOM")

@app.route("/api/register",methods=["POST"])
def register():
    data=request.get_json(force=True); name=str(data.get("username","")).strip()
    password=str(data.get("password",""))
    if not 3<=len(name)<=18 or not name.replace("_","").isalnum(): return jsonify(error="Username must be 3–18 letters, numbers, or underscores."),400
    if len(password)<8: return jsonify(error="Password must be at least 8 characters."),400
    starter_inventory={"1":500,"2":20,"21":10,"47":5,"48":5,"27":1}
    try:
        cur=db().execute("INSERT INTO users(username,password,inventory,achievements,created) VALUES(?,?,?,?,?)",
                         (name,pw_hash(password),json.dumps(starter_inventory), "[]",time.time()))
        db().commit()
        db().execute("INSERT INTO coin_transactions(user_id,amount,reason,created) VALUES(?,?,?,?)",(cur.lastrowid,25000,"Welcome bonus",time.time()))
        db().commit(); session["uid"]=cur.lastrowid
    except sqlite3.IntegrityError: return jsonify(error="That username is already taken."),409
    return jsonify(user=user_dict(current_user()))

@app.route("/api/login",methods=["POST"])
def login():
    d=request.get_json(force=True); u=db().execute("SELECT * FROM users WHERE username=?",(str(d.get("username","")).strip(),)).fetchone()
    if not u or not check_password_hash(u["password"],str(d.get("password",""))): return jsonify(error="Incorrect username or password."),401
    session["uid"]=u["id"]; return jsonify(user=user_dict(u))

@app.route("/api/logout",methods=["POST"])
def logout(): session.clear(); return jsonify(ok=True)

@app.route("/api/me")
def me():
    u=current_user()
    return jsonify(user=user_dict(u) if u else None,units=UNITS,maps=MAPS,max_players=MAX_PLAYERS)

@app.route("/api/buy",methods=["POST"])
@login_required
def buy():
    u=current_user(); d=request.get_json(force=True); unit=next((x for x in UNITS if x["id"]==d.get("unit_id")),None)
    if not unit: return jsonify(error="Unknown unit."),404
    inv=json.loads(u["inventory"]); key=str(unit["id"])
    if u["coins"]<unit["price"]: return jsonify(error="Not enough coins."),400
    inv[key]=inv.get(key,0)+1
    db().execute("UPDATE users SET coins=coins-?,inventory=? WHERE id=?",(unit["price"],json.dumps(inv),u["id"]))
    db().execute("INSERT INTO coin_transactions(user_id,amount,reason,created) VALUES(?,?,?,?)",(u["id"],-unit["price"],f"Unit acquired: {unit['name']}",time.time()))
    db().commit()
    return jsonify(user=user_dict(current_user()),message=f"Added {unit['name']} to inventory.")

@app.route("/api/room/create",methods=["POST"])
@login_required
def create_room():
    u=current_user(); d=request.get_json(force=True); map_name=d.get("map_name",MAPS[0])
    if map_name not in MAPS: return jsonify(error="Unknown map."),400
    code="".join(random.choices(string.ascii_uppercase+string.digits,k=5))
    state=new_room(code,u["username"],map_name)
    db().execute("INSERT INTO rooms(code,host,map_name,status,created,state) VALUES(?,?,?,?,?,?)",(code,u["username"],map_name,"lobby",time.time(),json.dumps(state))); db().commit()
    return jsonify(room=state)

@app.route("/api/room/join",methods=["POST"])
@login_required
def join_room():
    u=current_user(); code=str(request.get_json(force=True).get("code","")).upper().strip()
    row=db().execute("SELECT * FROM rooms WHERE code=?",(code,)).fetchone()
    if not row: return jsonify(error="Room not found."),404
    s=room_state(row)
    if s["status"]!="lobby": return jsonify(error="This match has already started."),400
    if any(p["username"]==u["username"] for p in s["players"]): return jsonify(room=s)
    if len(s["players"])>=MAX_PLAYERS: return jsonify(error="Room is full."),400
    team="A" if sum(p["team"]=="A" for p in s["players"])<=sum(p["team"]=="B" for p in s["players"]) else "B"
    s["players"].append({"username":u["username"],"team":team,"ready":False,"loadout":{},"joined":time.time()})
    save_room(code,s); return jsonify(room=s)

@app.route("/api/room/state/<code>")
@login_required
def get_room(code):
    row=db().execute("SELECT * FROM rooms WHERE code=?",(code.upper(),)).fetchone()
    if not row: return jsonify(error="Room not found."),404
    s=room_state(row)
    if not any(p["username"]==current_user()["username"] for p in s["players"]): return jsonify(error="You are not in this room."),403
    if s["status"]=="running" and time.time()>=s["ends"]:
        counts={t:sum(1 for r in s["map"]["regions"] if r["owner"] and any(p["username"]==r["owner"] and p["team"]==t for p in s["players"])) for t in ["A","B"]}
        s["status"]="finished"; s["winner"]="A" if counts["A"]>counts["B"] else ("B" if counts["B"]>counts["A"] else "draw")
        s["events"].append({"at":time.time(),"text":"Time expired. Territory majority decided the result."})
    if s["status"]=="finished":
        rewarded=s.setdefault("rewarded",[])
        for p in s["players"]:
            if p["username"] in rewarded: continue
            if s.get("winner") in (p["team"],"draw"):
                duration=max(1,min(30,int((time.time()-(s.get("started") or time.time()))/60)+1))
                reward=duration*500
                xp=duration*100
                rowprog=db().execute("SELECT xp FROM users WHERE username=?",(p["username"],)).fetchone()
                new_xp=rowprog["xp"]+xp
                db().execute("UPDATE users SET coins=coins+?,xp=?,level=? WHERE username=?",(reward,new_xp,level_for(new_xp),p["username"]))
                rewarded_user=db().execute("SELECT id FROM users WHERE username=?",(p["username"],)).fetchone()
                if rewarded_user:
                    db().execute("INSERT INTO coin_transactions(user_id,amount,reason,created) VALUES(?,?,?,?)",(rewarded_user["id"],reward,"Match reward",time.time()))
                if s.get("winner")==p["team"]:
                    rowu=db().execute("SELECT achievements FROM users WHERE username=?",(p["username"],)).fetchone()
                    ach=json.loads(rowu["achievements"])
                    if "First Victory" not in ach: ach.append("First Victory")
                    db().execute("UPDATE users SET achievements=? WHERE username=?",(json.dumps(ach),p["username"]))
                rewarded.append(p["username"])
        db().commit()
    save_room(code.upper(),s)
    return jsonify(room=s,server_time=time.time(),user=user_dict(current_user()))

@app.route("/api/room/action",methods=["POST"])
@login_required
def room_action():
    u=current_user(); d=request.get_json(force=True); code=str(d.get("code","")).upper()
    row=db().execute("SELECT * FROM rooms WHERE code=?",(code,)).fetchone()
    if not row: return jsonify(error="Room not found."),404
    s=room_state(row); player=next((p for p in s["players"] if p["username"]==u["username"]),None)
    if not player: return jsonify(error="You are not in this room."),403
    action=d.get("action")
    if action=="ready":
        player["ready"]=bool(d.get("ready",True))
        proposed=d.get("loadout",{}) if isinstance(d.get("loadout",{}),dict) else {}
        inv=json.loads(u["inventory"]); clean={}; total=0
        for key,value in proposed.items():
            try: uid=int(key); amount=int(value)
            except (TypeError,ValueError): return jsonify(error="Invalid loadout entry."),400
            if uid<1 or uid>len(UNITS) or amount<0 or amount>inv.get(str(uid),0): return jsonify(error="Loadout exceeds your owned inventory."),400
            clean[str(uid)]=amount; total+=amount
        if total>10000: return jsonify(error="Loadout limit is 10,000 units."),400
        player["loadout"]=clean
        if len(s["players"])>=2 and all(p["ready"] for p in s["players"]):
            s["status"]="running"; s["started"]=time.time(); s["ends"]=time.time()+MATCH_SECONDS
            # One headquarters per team; teammates share the team's strategic objective.
            team_b=next((p for p in s["players"] if p["team"]=="B"),None)
            if team_b:
                region=next((r for r in s["map"]["regions"] if r["id"]==6),None)
                if region: region["owner"]=team_b["username"]; region["hq"]=True
            s["events"].append({"at":time.time(),"text":"Match started. The 30-minute clock is running."})
    elif action=="claim":
        if s["status"]!="running": return jsonify(error="The match is not running."),400
        rid=int(d.get("region_id",-1))
        region=next((r for r in s["map"]["regions"] if r["id"]==rid),None)
        if not region: return jsonify(error="Unknown region."),404
        owner_player=next((p for p in s["players"] if p["username"]==region["owner"]),None) if region["owner"] else None
        if owner_player and owner_player["team"]==player["team"]: return jsonify(error="Your team already controls this region."),400
        # Abstract game rule: a team can expand from any adjacent teammate-controlled region.
        adjacent=False
        for a,b in s["map"]["links"]:
            neighbor_id=b if a==rid else (a if b==rid else None)
            if neighbor_id is not None:
                neighbor_owner=s["map"]["regions"][neighbor_id]["owner"]
                neighbor_player=next((p for p in s["players"] if p["username"]==neighbor_owner),None) if neighbor_owner else None
                if neighbor_player and neighbor_player["team"]==player["team"]: adjacent=True; break
        if not adjacent: return jsonify(error="Choose a region connected to one you control."),400
        region["owner"]=u["username"]
        s["events"].append({"at":time.time(),"text":f"{u['username']} secured {region['name']}."})
        if region["hq"]:
            s["status"]="finished"; s["winner"]=player["team"]
            s["events"].append({"at":time.time(),"text":"Headquarters captured. Match decided."})
    elif action=="withdraw":
        if s["status"]!="running": return jsonify(error="The match is not running."),400
        s["status"]="finished"; s["winner"]="B" if player["team"]=="A" else "A"
        s["events"].append({"at":time.time(),"text":f"{u['username']} withdrew from the match."})
    else: return jsonify(error="Unknown action."),400
    save_room(code,s)
    return jsonify(room=s)

@app.route("/api/room/list")
@login_required
def list_rooms():
    rows=db().execute("SELECT code,map_name,status,created,state FROM rooms WHERE status='lobby' ORDER BY created DESC LIMIT 20").fetchall()
    out=[]
    for r in rows:
        s=json.loads(r["state"]); out.append({"code":r["code"],"map":r["map_name"],"players":len(s["players"]),"max":MAX_PLAYERS})
    return jsonify(rooms=out)

@app.route("/api/achievement",methods=["POST"])
@login_required
def achievement():
    u=current_user(); d=request.get_json(force=True); name=str(d.get("name",""))
    allowed={"First Purchase","Growing Arsenal","First Victory","Beyond Humanity"}
    if name not in allowed: return jsonify(error="Unknown achievement."),400
    ach=json.loads(u["achievements"])
    if name not in ach: ach.append(name); db().execute("UPDATE users SET achievements=? WHERE id=?",(json.dumps(ach),u["id"])); db().commit()
    return jsonify(user=user_dict(current_user()))

@app.route("/api/coin-history")
@login_required
def coin_history():
    u=current_user()
    rows=db().execute("SELECT amount,reason,created FROM coin_transactions WHERE user_id=? ORDER BY id DESC LIMIT 50",(u["id"],)).fetchall()
    return jsonify(transactions=[{"amount":r["amount"],"reason":r["reason"],"created":r["created"]} for r in rows])

init_db()

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=False)
