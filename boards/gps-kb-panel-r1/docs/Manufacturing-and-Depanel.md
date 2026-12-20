# 连板制造与分板说明

2026-12-09。所有尺寸单位 mm；机械坐标以顶面左上角为 (0,0)，X 向右、Y 向下。贴片坐标另用左下角原点、Y 向上。

## 给板厂的加工备注

```
PocketLab-GPS-KB-Panel-R1
74 x 44 mm, 2 layers FR-4, 1.6 mm, 1 oz recommended.
Route the complete Edge.Cuts profile, including the two internal capsule cutouts.
Center routed channels are 2.0 mm wide, with R1 ends.
Retain all three solid bridges. Do not route through bridges. No V-cut, no mousebites.
Top copper GND tracks cross the bridges intentionally.
```

使用 ZIP 内 Edge_Cuts.gm1 的中心线定义成品边缘及槽轮廓，由板厂做刀具补偿。不要自行给 Gerber 加刀径偏置。内铣槽是 2 个 2 × 10 mm 的胶囊形开口，位置为 x=36…38、y=10…20 与 y=24…34；顶部和底部还有向板外敞开的中缝。

| 桥 | 最窄颈位置 | 建议剪切线 | GND 线中心 |
|---|---|---|---|
| 上 | x=37、y=6…10，4 mm | x=37、y=6…10 | y=8 |
| 中 | x=37、y=20…24，4 mm | x=37、y=20…24 | y=22 |
| 下 | x=37、y=34…38，4 mm | x=37、y=34…38 | y=36 |

因槽端为 R1，连接桥在板边 x=36/38 处较宽，4 mm 是中心最窄颈宽。没有按 4 mm 邮票孔桥加工：本设计是实心桥。2 mm 槽及最小 4 mm 实心桥参考 [JLCPCB 工艺能力](https://jlcpcb.com/capabilities/Eagle%20PCB%20to%20gerber%20files)；无 V-cut，因此不套用 V-cut 的 70 × 70 mm 门槛，参见 [PCB 尺寸说明](https://jlcpcb.com/help/article/pcb-dimensions)。实际工艺能力以制板厂确认为准。

未额外加入 SMT 传送工艺边、定位孔或专用光学基准点。实际贴片厂如果要求工艺边，应按其设备要求增补，并重新确认外形、BOM/CPL 原点与计费尺寸；不要让厂家直接取消中间连接桥。

## 分板

1. 断开主机、外接电源及所有排线，取出 SD 卡，拔掉外接 GNSS 线束。
2. 最好在补焊通孔连接器之前分板；若已经贴片，支撑连接桥附近两侧基板，避免工具挤压卡座和器件。
3. 使用适合 1.6 mm FR-4 的 PCB 剪钳/分板工具，依次沿 3 处 `CUT` 中线剪断。普通小电子水口钳不保证能切断 4 mm 宽的实心 FR-4 桥，不靠弯折板子折断。
4. 每侧残边约 1 mm，修到 KB 右边 x=36、GPS 左边 x=38。清除粉屑、铜丝和毛刺；剪口的 GND 铜断面正常存在，不要让毛刺接触其他导体。
5. 分离后检查每块板的连接器地脚与板内 GND 导通，并检查 5V/3.3V 对地无装配短路。两块彼此隔开且没有外部连线时，其 GND 不再导通。

此结构的 GND 跨桥线只用于连板共地，不作为仪器长期依赖的大电流回流路径。分开后每块依靠自身 IDC 排线地线回到主机。

## 装配和开孔

KB 卡槽朝下，卡座信号触点留在板内；插入后的卡尾预计超出原板下边约 1.9 mm，壳体留按压空间。左右两块 IDC 简牛均朝板上侧，锁口和 1 脚不因拼板镜像。GPS 外接头 J102 为 1×5 / 2.54 mm，顶视左至右 5V、GND、GPS TX、GPS RX、PPS。所有 PCB 元件在正面。
