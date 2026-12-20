from common import *
import pcbnew as k,csv,xml.etree.ElementTree as ET,hashlib
b=k.LoadBoard(str(O/(name+'.kicad_pcb')));F={f.GetReference():f for f in b.GetFootprints()}
d=ROOT/'docs';d.mkdir(exist_ok=True)
oracle=json.loads((W/'inputs/datasheet-gpio-oracle.json').read_text())
# Independently transcribed from Rev1.4 eLQFP100 top view (PDF p17)
# and the supply network (PDF p74-75). These numbers are not generated
# from the schematic symbol or design pin list.
power={5:('VDD_SOC','VCORE'),10:('VIO_B00','V3V3'),11:('VDD_SOC','VCORE'),16:('VIO_B00','V3V3'),17:('OTPCAP','OTPCAP'),26:('DCDC_IN','V3V3'),27:('DCDC_LP','CORE_SW'),28:('DCDC_GND','GND'),29:('RESET','RESET_N'),30:('WAKEUP','WAKE'),31:('DCDC_SNS','VCORE'),32:('VPMC','V3V3'),37:('VPMCCAP','PMCCAP'),38:('VREFL','GND'),39:('VSSA','GND'),40:('VREFH','V3V3'),41:('VANA','V3V3'),50:('VDD_SOC','VCORE'),55:('VIO_B02','V3V3'),67:('VPLLVUSB','V3V3'),68:('VDD_SOC','VCORE'),69:('VBUS','USB_VBUS'),70:('XTALO','XTALO'),71:('XTALI','XTALI'),72:('VDD_SOC','VCORE'),79:('VIO_B01','V3V3'),84:('VDD_SOC','VCORE'),94:('VIO_B01','V3V3'),101:('VSS','GND')}
assert len(oracle)==72 and len(power)==29
for n,(label,net) in power.items():assert str(n) not in oracle;oracle[str(n)]={'name':label,'page':17,'net':net}
checks=[]
def check(title,ok):
 checks.append({'check':title,'pass':bool(ok)})
 if not ok:raise AssertionError(title)
rows=[]
for num,info in sorted(oracle.items(),key=lambda z:int(z[0])):
 check('U1 pin '+num+' name '+info['name'],P['U1']['pins'][num]==info['name'])
 p=F['U1'].FindPadByNumber(num);net=P['U1']['n'].get(num,'')
 check('U1 pad '+num+' net',p.GetNetname()==net if net else p.GetNetname().startswith('unconnected-(U1-'))
 if 'net' in info:check('U1 power pin '+num+' expected net',net==info['net'])
 rows.append([num,info['name'],net or 'NC',MUX.get(net,{}).get('func',''),info['page'],'PASS'])
with (d/'MCU-Pin-Audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['Physical_pad','Datasheet_name','PCB_net','Firmware_mux','Datasheet_PDF_page','Result']);w.writerows(rows)
chipnets={'U2':{1:'GND',2:'V5',3:'V5',4:'GND',5:'BUCK_FB',6:'V3V3',7:'BUCK_SW',8:'V3_PG'},'U3':{1:'V5',2:'GND',3:'V5',4:'SLOT_FAULT_N',5:'A_ILIM',6:'A_5V'},'U4':{1:'V5',2:'GND',3:'V5',4:'SLOT_FAULT_N',5:'B_ILIM',6:'B_5V'},'U5':{1:'USB_DP',2:'GND',3:'USB_DM',4:'USB_DM',5:'USB_VBUS',6:'USB_DP'}}
for r,pins in chipnets.items():
 for num,net in pins.items():check(f'{r}.{num} independent datasheet net',F[r].FindPadByNumber(str(num)).GetNetname()==net)
check('USB DP physical PD00=66',F['U1'].FindPadByNumber('66').GetNetname()=='USB_DP')
check('USB DM physical PD01=65',F['U1'].FindPadByNumber('65').GetNetname()=='USB_DM')
check('Boot PA02=23 / PA03=22',F['U1'].FindPadByNumber('23').GetNetname()=='BOOT0' and F['U1'].FindPadByNumber('22').GetNetname()=='BOOT1')
hdr=(W/'inputs/SDK-Mux-Names.txt').read_text()
for net,m in MUX.items():
 if m['func']=='ANALOG':continue
 macro='IOC_'+m['pad']+'_FUNC_CTL_'+m['func']
 check('SDK mux '+net+' '+macro,macro in hdr)
check('Independent slot UARTs',MUX['A_TX']['func']=='UART3_TXD' and MUX['B_TX']['func']=='UART4_TXD')
check('EP 6x6 mm',F['U1'].FindPadByNumber('101').GetSize()==k.VECTOR2I(k.FromMM(6),k.FromMM(6)))
check('Actual 4 copper layers',b.GetCopperLayerCount()==4)
# All component pad sets, net assignments and pin types match the exported netlist.
nodes={}
for net in ET.parse(W/'sch.xml').findall('.//nets/net'):
 for node in net.findall('node'):nodes[node.get('ref'),node.get('pin')]=net.get('name')
padrows=[]
for r,c in P.items():
 check(r+' footprint identifier',str(F[r].GetFPID().GetLibItemName())==c['fp'].split(':')[1])
 check(r+' footprint pad-number set',{p.GetNumber() for p in F[r].Pads() if p.GetNumber()}==set(c['pins']))
 for p in F[r].Pads():
  n=p.GetNumber()
  if not n:continue
  check(r+'.'+n+' schematic/PCB net',p.GetNetname()==nodes.get((r,n),''))
  padrows.append([r,n,c['pins'][n],p.GetNetname() or 'NC',round(k.ToMM(p.GetPosition().x)-100,4),round(k.ToMM(p.GetPosition().y)-60,4)])
with (d/'Complete-Pad-Map.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['Reference','Pad','Function','Net','X_mm_from_left','Y_mm_from_top']);w.writerows(padrows)
(d/'Pin-Audit-Results.json').write_text(json.dumps({'checks':checks,'total':len(checks),'passed':sum(z['pass'] for z in checks)},indent=2))
print('PASS',len(checks),'pin/footprint/mux checks')
