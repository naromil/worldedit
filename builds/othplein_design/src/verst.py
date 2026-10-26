
import sys, json, collections
sys.path.insert(0,'/home/naromil/Tools/worldedit'); sys.path.insert(0,'/home/naromil/Tools/worldedit/vision')
import assets
stack=assets.Stack.from_instance()
rows=json.load(open('/home/naromil/Tools/worldedit/builds/othplein_design/design.json'))
bad=collections.Counter(); kinds=collections.Counter()
for r in rows:
    st = r['block'] if ':' in r['block'] else 'minecraft:'+r['block']
    res = stack.resolve(st)
    kinds[type(res).__name__] += 1
    if isinstance(res, assets.Unresolved):
        bad[st.split('[')[0]] += 1
print('resolve:', dict(kinds))
for k,v in bad.most_common(): print('  unresolved', k, v)
