"""Bounded logic/corner checks, not a manufacturer model of STUSB4500L or S8261."""
from pathlib import Path
import itertools,json,subprocess,numpy as np
W=Path(__file__).resolve().parent
S=W
S.mkdir(exist_ok=True)
T=W/'input-logic-cases';T.mkdir(exist_ok=True)
rows=[]
for vi,temp,vol,flags in itertools.product([4.75,5,5.5],[-20,25,85],[0,.4],[(0,0),(1,0),(0,1),(1,1)]):
 a,b=flags;name=f'v{vi}_t{temp}_l{vol}_{a}{b}'
 # Open-drain flags are voltage sources plus controlled series resistance.
 # BJT Gummel-Poon and diode parameters are representative, not vendor-certified corners.
 cir=f'''PocketLab R2 input qualification logic
Vbus vbus 0 {vi}
Vlow low 0 {vol}
R15 rp15 low {20 if a else 1e10}
R3a rp3 low {20 if b else 1e10}
Rbase vbus base 47k
Rdown base 0 33k
DZ 0 base Z3V3
Q10 ctl base rp15 N3904
D3 ctl rp3 Schottky
Rpull3 vbus rp3 10k
Rgs vbus gate 100k
Rgate ctl gate 10k
Cgs gate vbus 10n
* Real MOS is verified by its data-sheet Rds at Vgs, not this logic test.
.model N3904 NPN(IS=6.7f BF=100 VAF=74 IKF=.067 CJE=4.5p CJC=3.6p TF=.3n)
.model Schottky D(IS=200n N=1.05 RS=2 CJO=10p BV=30 IBV=10u)
.model Z3V3 D(IS=1n N=1.5 BV=3.3 IBV=5m)
.temp {temp}
.control
op
let vsg=v(vbus)-v(gate)
let i15=(v(rp15)-v(low))/{20 if a else 1e10}
let i3=(v(rp3)-v(low))/{20 if b else 1e10}
set wr_singlescale
set wr_vecnames
wrdata {name}.dat vsg v(rp15) v(rp3) i15 i3
quit
.endc
.end
'''
 (T/(name+'.cir')).write_text(cir)
 r=subprocess.run(['ngspice','-b',name+'.cir'],cwd=T,capture_output=True,text=True)
 (T/(name+'.log')).write_text(r.stdout+r.stderr)
 assert r.returncode==0,(name,r.stderr)
 data=np.loadtxt(T/(name+'.dat'),skiprows=1).reshape(-1)
 vsg,rp15,rp3,i15,i3=data[1:]
 passed=(vsg>2.5 if a or b else abs(vsg)<.05) and rp15<4.5 and max(i15,i3)<.004
 rows.append(dict(VBUS=vi,temp_C=temp,flag_VOL=vol,flag_1p5=a,flag_3=b,Vsg=vsg,RP15_V=rp15,RP3_V=rp3,I15_A=i15,I3_A=i3,pass_check=bool(passed)))
assert all(x['pass_check'] for x in rows)
(S/'Input-Logic-Corners.json').write_text(json.dumps({'description':'72 ngspice DC cases; open-drain flags represented by 20ohm sinks or10Gohm off; representative BJT/diode models. Not USB attach timing, leakage characterization or PMOS SOA validation.','cases':rows},indent=2))
# Datasheet bounds and explicitly stated conservative board assumptions.
vnom=1.204*(1+184/56.2)
vmin=1.186*(1+184*.999/(56.2*1.001))
vmax=1.222*(1+184*1.001/(56.2*.999))
calc={
 'boost_raw_nominal_V':vnom,'boost_raw_min_V':vmin,'boost_raw_max_V':vmax,
 'AP2111_Ron_hot_max_ohm':.140,'AP2111_loss_at2A_hot_W':4*.140,
 'AP2111_thetaJA_reference_C_per_W':110,'AP2111_reference_board_copper_oz':2,
 'AP2111_Tj_estimate_at60C_2A_reference_board_C':60+4*.140*110,
 'AP2111_Tj_at60C_2A_thetaJA160_sensitivity_C':60+4*.140*160,
 'output_min_2A_excluding_PCB_cable_V':vmin-2*.140,
 'input_limit_1p5_max_A':390/(274*.99),'input_limit_3_max_A':390/(137*.99),
 'battery_current_at2p86V_85pct_eff_2Aout_A':vnom*2/(2.86*.85),
 'UVLO_typ_V':.6*(1+40.2/10),'UVLO_min_V':.57*(1+40.2*.999/(10*1.001)),
 'UVLO_max_V':.63*(1+40.2*1.001/(10*.999)),
 'S8261ABM_OVP_min_V':4.28-.025,'BQ25895_charge_reg_max_V':4.208*1.005,
 'S8261ABM_UVP_V':2.8,'S8261ABM_OCD_min_V':.085,
 'shunt_ohm':.003,'MOS_Rds_max25C_2p5V_each_ohm':.0032,
 'MOS_temperature_multiplier_assumed':1.8,
 'sense_path_additional_copper_budget_ohm':.002,
 'OC_min_with2mohm_copper_budget_A':.085/(2*.0032*1.8+.003*1.01+.002),
 'OC_min_with6mohm_copper_sensitivity_A':.085/(2*.0032*1.8+.003*1.01+.006),
}
(S/'R2-Design-Calculations.json').write_text(json.dumps(calc,indent=2))
print('Logic cases',len(rows),'pass; worst off Vsg',max(abs(x['Vsg']) for x in rows if not x['flag_1p5'] and not x['flag_3']))
print(json.dumps(calc,indent=2))
