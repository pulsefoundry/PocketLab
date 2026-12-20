from common import *
import pcbnew as k,collections
b=k.LoadBoard(str(O/(name+'.kicad_pcb')));rows=[]
def mmpt(p):return [round(k.ToMM(p.x)-100,6),round(160-k.ToMM(p.y),6)]
for t in b.GetTracks():
 if type(t)==k.PCB_VIA:rows.append(dict(kind='round',plated=True,xy=mmpt(t.GetPosition()),diameter=k.ToMM(t.GetDrill())))
for f in b.GetFootprints():
 for p in f.Pads():
  d=p.GetDrillSize()
  if not d.x:continue
  rows.append(dict(kind='round' if d.x==d.y else 'slot',plated=p.GetAttribute()!=k.PAD_ATTRIB_NPTH,xy=mmpt(p.GetPosition()),diameter=k.ToMM(min(d.x,d.y)),length=k.ToMM(max(d.x,d.y)),ref=f.GetReference(),pad=p.GetNumber()))
(W/'expected-drills.json').write_text(json.dumps(rows,indent=2));print('PCB holes',len(rows));print('vias',sum(type(t)==k.PCB_VIA for t in b.GetTracks()))
