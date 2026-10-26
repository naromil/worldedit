
import sys, json, collections
sys.path.insert(0,'/home/naromil/Tools/worldedit'); sys.path.insert(0,'/home/naromil/Tools/worldedit/quarterchunk')
import design as D
rows=json.load(open('/home/naromil/Tools/worldedit/builds/othplein_design/design.json'))
def solid(x,y,z): return D.WORLD.get((x,y,z)) is not None
lamps=[r for r in rows if 'lantern' in r['block']]
nix=[r for r in rows if 'nixie' in r['block']]
floating=[]
for r in lamps:
    x,y,z=r['x'],r['y'],r['z']
    if not (solid(x,y-1,z) or any(solid(x+dx,y,z+dz) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))):
        floating.append((x,y,z))
print('wall lanterns:', len(lamps), 'floating:', len(floating))
if floating:
    print('   e.g.', floating[:5], ' local:', [(x%8, z%8, (y-6)%8) for x,y,z in floating[:5]])
print('nixie tubes:', len(nix), 'unsupported:', sum(1 for r in nix if not solid(r['x'], r['y']-1, r['z'])))
