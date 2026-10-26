
import sys, json
sys.path.insert(0,"/home/naromil/Tools/worldedit"); sys.path.insert(0,"/home/naromil/Tools/worldedit/quarterchunk")
import design as D
D.PLACED.update({(r["x"],r["y"],r["z"]): r["block"] for r in json.load(open("/home/naromil/Tools/worldedit/builds/othplein_design/design.json"))})
for key in [(-15,12,34),(-14,9,43)]:
    c = D.CELLS[key]
    print("CELL", key, "cls", c.cls, "walls", c.walls, {s:c.door_cols(s) for s in c.walls})
    free=set()
    for lx in range(1,7):
        for lz in range(1,7):
            p=c.wcoord(lx,1,lz)
            if D.wget(*p) is None and p not in D.PLACED: free.add((lx,lz))
    doors=set()
    for s in c.walls:
        for t in c.door_cols(s): doors.add({"N":(t,1),"S":(t,6),"W":(1,t),"E":(6,t)}[s])
    for s in "NESW":
        if s not in c.walls: doors.add({"N":(4,1),"S":(4,6),"W":(1,4),"E":(6,4)}[s])
    doors &= free
    seen=set(); st=list(doors)
    while st:
        cur=st.pop()
        if cur in seen or cur not in free: continue
        seen.add(cur); lx,lz=cur
        for nb in ((lx+1,lz),(lx-1,lz),(lx,lz+1),(lx,lz-1)):
            if nb in free and nb not in seen: st.append(nb)
    print("  free",len(free),"reachable",len(seen),"doors",sorted(doors))
    for lx in range(1,7):
        print("   "+" ".join("." if (lx,lz) in seen else ("#" if (lx,lz) in free else "x") for lz in range(1,7)))
    print("  placed here:", {p:D.PLACED[p] for p in D.PLACED if c.wcoord(1,1,1)[0]<=p[0]<=c.wcoord(6,1,6)[0] and c.wcoord(1,1,1)[2]<=p[2]<=c.wcoord(6,1,6)[2] and p[1]<=c.walk+2})
