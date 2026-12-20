from pathlib import Path
from gerbonara import GerberFile,ExcellonFile,LayerStack
import json,math,warnings,collections,re,hashlib
warnings.filterwarnings('ignore',message='.*G90 header statement found.*',category=SyntaxWarning)
root=Path(__file__).resolve().parent.parent;d=root/'manufacturing/gerber';checks=[]
def check(s,ok):
 checks.append(dict(check=s,pass_=bool(ok)))
 assert ok,s
expected=json.loads((root/'verification/expected-drills.json').read_text());actual=[]
for suffix,plated in [('PTH',True),('NPTH',False)]:
 e=ExcellonFile.open(d/f'PocketLab-Main-R1-{suffix}.drl')
 for o in e.objects:
  if type(o).__name__=='Flash':actual.append(dict(kind='round',plated=plated,xy=[o.x,o.y],diameter=o.aperture.diameter))
  else:actual.append(dict(kind='slot',plated=plated,xy=[(o.x1+o.x2)/2,(o.y1+o.y2)/2],diameter=o.aperture.diameter,length=math.hypot(o.x2-o.x1,o.y2-o.y1)+o.aperture.diameter))
check('Drill object count',len(actual)==len(expected))
for n,x in enumerate(expected):
 matches=[i for i,y in enumerate(actual) if x['kind']==y['kind'] and x['plated']==y['plated'] and math.dist(x['xy'],y['xy'])<.001 and abs(x['diameter']-y['diameter'])<.00001 and (x['kind']=='round' or abs(x['length']-y['length'])<.001)]
 check('PCB/excellon hole '+str(n+1),bool(matches));actual.pop(matches[0])
check('No extra drill hits',not actual)
s=LayerStack.open(d);check('11 Gerber layers',len(s.graphic_layers)==11)
outline=s.graphic_layers['mechanical','outline'].objects;points=collections.Counter((round(x,4),round(y,4)) for o in outline for x,y in [(o.x1,o.y1),(o.x2,o.y2)])
check('Closed 80x100 mm outline at fabrication origin',points==collections.Counter({(0,0):2,(0,100):2,(80,100):2,(80,0):2}))
paste=GerberFile.open(d/'PocketLab-Main-R1-F_Paste.gtp');ep=[o for o in paste.objects if type(o).__name__=='Flash' and 37<o.x<43 and 49<o.y<55]
check('Nine EP stencil windows',len(ep)==9);check('EP stencil area 20.25 mm2',abs(sum(o.aperture.w*o.aperture.h for o in ep)-20.25)<1e-6)
for o in ep:check('EP stencil avoids thermal hole',all(math.hypot(max(abs(o.x-x)-o.aperture.w/2,0),max(abs(o.y-y)-o.aperture.h/2,0))>.17 for x in [37.4,42.6] for y in [49.4,54.6]))
cu=(d/'PocketLab-Main-R1-F_Cu.gtl').read_text();nums=set(re.findall(r'%TO.P,U1,(\d+),',cu));check('101 numbered MCU pads in actual copper Gerber',nums==set(map(str,range(1,102))))
check('B.Paste is intentionally empty',len(s.graphic_layers['bottom','paste'].objects)==0)
for side in ['top','bottom']:(root/'docs'/('Gerber-'+side+'.svg')).write_text(str(s.to_pretty_svg(side=side,margin=1)))
result={'tool':'gerbonara independent readback','total':len(checks),'passed':sum(z['pass_'] for z in checks),'drills':{'PTH':363,'NPTH':6,'PTH_slots':4},'board_size_mm':[80,100],'checks':checks,'parser_note':'KiCad Excellon places G90 after M95; gerbonara emits a header-placement warning. All coordinates, diameters and slot lengths were independently matched to the PCB.'}
(root/'docs/validation/Gerber-Readback.json').write_text(json.dumps(result,indent=2));print('PASS',len(checks),'fabrication readback checks')
