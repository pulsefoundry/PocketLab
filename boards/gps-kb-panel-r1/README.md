# PocketLab GPS + 离线知识库连板 R1

2026-12-09。由已审查的 KB-R1 和 GPS-R1 制成一块物理相连、可剪开的双模块原型连板。**1 块连板 = 1 块知识库板 + 1 块 GPS 转接板**。本包是连板制造文件，不包含主板和环境模块。

## 制造文件

- 裸板文件：`manufacturing/PocketLab-GPS-KB-Panel-R1-Gerber.zip`。
- 原理图及 PCB：`hardware/PocketLab-GPS-KB-Panel-R1.kicad_pro`，KiCad 10.0.5 原生工程，包含本地符号/封装库。
- 厂贴配对：`manufacturing/BOM-SMT-Factory.csv` + `manufacturing/CPL-Top-Factory.csv`，**32 个 SMT 装配位置 / 连板**。
- 完整 BOM：`manufacturing/BOM-All.csv`，**37 个元件 / 连板**；手焊清单 `BOM-Hand-Solder.csv` 包含 3 个通孔连接器和 2 颗ST USBLC6-2SC6（U3/U4）。
- 外接件：`manufacturing/External-Parts-One-Panel.csv`；含排线、成品 GNSS 小板/天线、存储卡等，均不包含在裸板加工里。
- 审查结果：`docs/Review-Report.md`；加工/分板说明：`docs/Manufacturing-and-Depanel.md`；机械示意：`docs/Panel-Mechanical.pdf`。

## 已固定的结构

| 项目 | 参数 |
|---|---|
| 连板外接尺寸 | 74 × 44 mm |
| 工艺 | 2 层 FR-4、1.6 mm、建议 1 oz 铜 |
| 左侧 KB / 右侧 GPS | 各 36 × 44 mm，修边后尺寸 |
| 中间槽 | 2 mm 宽，R1 槽端；上下开口槽 + 2 个内部封闭槽 |
| 连接桥 | 3 个实心 FR-4 桥，最窄处 4 mm；没有 V 槽、没有邮票孔 |
| 跨板电气连接 | 每桥一条顶层 0.30 mm GND 线，共 3 条 |
| 电源及信号 | 两侧各自独立，没有跨桥连接 |
| GPS 位号 | 原位号数字加 100，例如 J1→J101、J2→J102、U1→U101 |

每块板保留完整的独立 GND 网络。断电后用适合 1.6 mm FR-4 的 PCB 剪钳剪开连接桥，沿中线剪开后每侧约留 1 mm 凸边，再修平至各自 36 mm 宽。**不要徒手掰装好元件的连板。** 跨桥 GND 在剪口留下铜断面，修边后清除铜屑、毛刺并检查绝缘，尤其避免与金属外壳接触。

坐标文件原点在连板左下角，单位 mm、Y 向上、顶面视角；GPS 的 X 已平移 +38 mm。**不要混用原单板 BOM/CPL。** 装配厂仍需按装配图校对自有料库吸取角度和芯片 1 脚。

## 核对结果与使用边界

整板 ERC、DRC、未连接和原理图一致性问题全部为 0；848 项 PCB 检查及 501 项 Gerber/机械回读检查通过，包含 75 项关键引脚、174 个有编号焊盘和 85 个钻孔。分离电路模型确认两侧都不依赖连接桥才能连地；保留真实剪口 GND 铜短端的模型也没有未连接网络，仅出现每侧 3 处预期的剪口露铜及 3 条 GND 短端悬空提示，见审查报告。

电气仿真沿用未改动的单板 SPI/UART/I²C 集中参数模型及 LDO 稳态计算，电路模型与汇总结果在 `simulation/`。这次没有执行机械断裂力学、射频或实板功能测试。主机资料检索/阅读与 GPS 应用固件仍需开发和实物联调。

制板时请注明包含两种设计，采用铣槽和连接桥拼板。
