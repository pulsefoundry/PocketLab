# PocketLab Main R1 — 交付审查报告

> 此文记录制板前的检查。后续进度见[首板实测报告](../../../firmware/selftest/实测报告.md)。

**结论：主控板的原理图、PCB、Gerber、钻孔与装配资料已完成，电气规则、布线连通性、逐脚核对及制造文件回读均通过。本版作为首轮样板交付；未进行实板上电或整机性能认证。**

日期：2026-12-09。EDA：KiCad 10.0.5。PCB：80 × 100 mm、4 层、1.6 mm。主控 HPM6P81IPB1；两个模块接口在顶部，USB-C 在底部，microSD 在右侧。范围为主控板，显示适配板、功能模块和两节 18650 的电源板不在本次 Gerber 中。

## 检查结果与证据

|项目|结果|证据文件|
|---|---|---|
|原理图 ERC|0 条违规|`validation/ERC.json`|
|PCB DRC，包含所有走线错误及错误/警告/排除级别|0 条违规|`validation/DRC.json`|
|PCB 未连接|0|同上|
|原理图 / PCB 一致性|0 个问题|同上|
|引脚、封装、复用与网络核对|1019 / 1019 通过|`Pin-Audit-Results.json`|
|MCU 逐脚表|100 个外引脚 + 101 号裸露焊盘|`MCU-Pin-Audit.csv`|
|Gerber 与钻孔独立回读|386 / 386 通过|`validation/Gerber-Readback.json`|
|电源与 RC 瞬态仿真|5 个算例完成|`Simulation-Report.md`、`../simulation/`|
|图面目检|四层铜、正反面 Gerber、装配图、3 页原理图和 2 页钻孔图已查看|本目录 SVG / PDF|

检查使用项目中的启用规则，没有通过添加违规排除项来放行短路、断线或间距错误。报告保留了 KiCad 默认关闭的检查：DRC 的 courtyard 缺失、过孔中心对齐、调谐形状、封装过滤器/类型匹配共 5 类；ERC 的单次全局标签、四向连接点、SPICE 模型、封装过滤器共 4 类。符号与封装的焊盘号/网络映射另外经过脚本逐项核对；SPICE 使用独立网表。0 违规不代表所有物理风险均可由 EDA 自动发现。

## 引脚及封装重点核对

MCU 对照 HPM6P00 Rev 1.4 数据手册的 **eLQFP100** 引脚图及逐脚表，不能套用 EVK 的 176 引脚封装。GPIO 编号从数据手册表格单独提取，电源和专用脚另行核对；管脚复用与 HPM SDK 的 HPM6P81 `hpm_iomux.h` 比较。结果与原理图导出网表及 PCB 实际焊盘再次匹配。

|检查重点|本板落实|
|---|---|
|U1 封装|14 × 14 mm、0.5 mm 脚距，6 × 6 mm 裸露 GND 焊盘；101 号接地；4 个 Ø0.3 mm 热过孔|
|VDD_SOC|5、11、50、68、72、84 接 VCORE，未误接 3.3 V|
|内部 DCDC|26 DCDC_IN 接 3.3 V；27 DCDC_LP 接 L1 开关端；28 DCDC_GND 接地；31 DCDC_SNS 接 VCORE|
|模拟、PMC、PLL 供电|VPMC、VANA、VREFH、VPLLVUSB 与对应去耦核对；VREFL/VSSA 接地；OTPCAP、VPMCCAP 仅接其指定电容网络|
|BOOT 与 RESET|PA02 为 23 脚，PA03 为 22 脚；正常均下拉，BOOT 按键抬高 PA02；RESET 为 29 脚|
|USB 数据与检测|PD00 / 66 为 D+，PD01 / 65 为 D−；69 为 VBUS 检测；U5 的 1/6 接 D+、3/4 接 D−、2 接地、5 接 USB VBUS|
|U2 TPS62160DGKR|PGND1、VIN2、EN3、AGND4、FB5、VOS6、SW7、PG8；使用 MSOP-8，未混用带裸露焊盘的其他封装|
|U3/U4 TPS25221DBVR|IN1、GND2、EN3、FAULT4、ILIM5、OUT6；SOT-23-6；FAULT 为开漏并联|
|两个插槽的 UART|A 使用 UART3；B 改为 PB16/PB17 的 UART4，消除了两槽争用同一 UART 控制器的问题|
|晶振|24 MHz、3225 四脚封装；1/3 为晶体端、2/4 为壳地；串联 10 Ω、并联 1 MΩ、两只 12 pF 负载电容按参考电路配置，实际负载/起振仍需验证|
|microSD|DM3D-SF 的 1–8 信号、9/10 检卡开关及 SH 屏蔽壳分别核对；SPI 模式与 LCD 分离片选|
|USB-C|A/B 对应 D+/D− 对接；CC1/CC2 各 5.1 kΩ；SBU 悬空；屏蔽壳接地；两个定位孔 NPTH、四个外壳槽 PTH|
|模块连接器|Würth 61202021721，2×10、2.54 mm、直角带护套；按厂家推荐使用 Ø1.1 mm 孔；每槽保留约 34×17 mm 区域|
|调试与电源防误插|J6 是自定义 RISC-V JTAG；J7 改成 2.0 mm 排针，避免与 J3 的 JST PH 四针电源外形相同|

各封装的实际 pad-number 集合、所有 461 条带编号焊盘记录及其网络均已与原理图匹配。详见 `Complete-Pad-Map.csv`。重复 pad 编号的开关脚、USB 屏蔽焊盘等作为多条物理焊盘记录保留。

## 布线与制造检查

板上 115 个需采购/装配的零件分成 40 组 BOM；其中 108 个贴片件、7 个通孔连接器。另有 6 个 PCB 测试点及 4 个安装孔封装。共有 279 个贯通过孔，其中 79 个为 GND；所有过孔均为 0.60 / 0.30 mm，不依赖盲埋孔或微孔。

最细走线 0.15 mm，默认网络间距 0.20 mm，铜到板边 0.50 mm，铜到非同网钻孔 0.20 mm，孔到孔 0.25 mm。L2 保持连续 GND；L3 放置辅助信号与电源并覆地，USB 路径对应区域设置内层布线禁区，保留回流参考。MCU 内部 DCDC 的 CORE_SW 铜走线合计约 2.89 mm，U2 的 BUCK_SW 约 2.50 mm，局部开关环路保持紧凑。

USB 没有做 480 Mbit/s 阻抗/眼图验证，首版仅以 Full Speed 12 Mbit/s 为固件验证目标。Gerber 的层序、正负极性和原点已回读；闭合板框按轮廓中心线为 80 × 100 mm。全部 369 个钻孔/槽逐个匹配到 PCB 的坐标、孔径、镀铜属性及槽长，其中 PTH 363 个（含 4 个槽），NPTH 6 个。

U1 裸露焊盘的九个 1.5×1.5 mm 钢网开口合计 20.25 mm²，为 6×6 mm 焊盘的 56.25%；窗口不覆盖四个热过孔钻孔。热过孔背面盖油；盖油不能等同于树脂填孔，首板需检查中心焊盘吸锡及空洞。USB 接地焊盘圆角在保留外形尺寸的前提下调整，解决定位孔邻近铜间距。正面贴片、背面无贴片，B.Paste 文件有意为空。

独立回读工具为 gerbonara。它对 KiCad Excellon 的 G90 位于 M95 后给出一个解析格式提示，但文件可完整解析，全部孔位/槽位已与 PCB 数值匹配。Gerber 导出禁用了 aperture macro 以提高 CAM 兼容性。

## 仿真结论

三组降压瞬态算例覆盖 4.75 / 5.00 / 5.25 V 输入，输出有效容量 22 µF 或 11 µF，负载 0.1 ↔ 0.7 A。输出范围约 3.295–3.317 V。限流模型故障后稳定在约 0.701 A，故障移除后恢复；短路瞬间存在微秒级约 9.95 A 模型尖峰。复位 RC 与 100 kHz I2C 的上升时间也已计算并运行瞬态仿真。详细条件、测量区间、模型哈希和限制见独立仿真报告。

没有把模型结果当作实板测量，也没有声明 MCU、内部 DCDC、600 MHz、晶振起振或整机已经仿真通过。

## 使用边界与首板验证

本板从 J3 接收稳压 5 V，建议外部电源板连续提供 2 A；USB-C 为自供电数据口，不能从它给主板或电池充电。两节 18650 按后续独立 1S2P 电源板方案管理，不能直接接主板。模块供电 5 V、信号 3.3 V，每槽连续预算 0.5 A，必须关机更换。

首板先用限流台式电源检查各电源轨和复位，再通过 UART0/JTAG 从低速程序启动；按对应 HPM 型号配置 SiP Flash group 2，升至 600 MHz 前设置正确核心电压。随后验证 USB、SD、显示、两个模块插槽，再测试全部负载的电流、压降和温升。`firmware/pinmap.json` 只提供引脚映射，不是可直接烧录且已验证的固件。

装配采购还需为 BOM 中按规格列出的通用无源件填写供应商料号。特别是 C21/C22，44 µF 标称不等于工作偏压下的有效容量；两者合计有效容量须满足 HPM 要求的 33–66 µF。板上不包含市电测量输入保护或测量类别隔离，未来万用表等模块需独立设计。

## 资料来源

- [HPM6P00 产品资料入口](https://doc.hpmicro.com/product-center/microcontroller/hpm6p00)；[本次使用的 Rev 1.4 数据手册](https://atta.szlcsc.com/upload/public/pdf/source/20251230/FEBDCEAF5E9DA069B2D3A4B0FD2F0C7D.pdf)。eLQFP100 引脚图 PDF 第 17 页，电源连接 PDF 第 74–75 页；逐脚来源页码见 CSV。
- [HPM6P81 SDK IOMUX](https://raw.githubusercontent.com/hpmicro/hpm_sdk/main/soc/HPM6P00/HPM6P81/hpm_iomux.h)；[HPM6P00 EVK board.c](https://raw.githubusercontent.com/hpmicro/hpm_sdk/main/boards/hpm6p00evk/board.c)。EVK 用作电路/软件配置参考，没有套用其不同封装的物理引脚号。
- [TPS62160](https://www.ti.com/lit/ds/symlink/tps62160.pdf)、[TPS25221](https://www.ti.com/lit/ds/symlink/tps25221.pdf)、[USBLC6-2](https://www.st.com/resource/en/datasheet/usblc6-2.pdf)。
- [Würth 61202021721](https://www.we-online.com/components/products/datasheet/61202021721.pdf)、[Hirose DM3](https://media.digikey.com/pdf/Data%20Sheets/Hirose%20PDFs/DM3_Series_MicroSD.pdf)、[Bourns SRN4018](https://www.bourns.com/docs/product-datasheets/srn4018.pdf)、[24 MHz 晶振资料](https://www.micros.com.pl/mediaserver/Q24.000_3.2x2.5_Y_0001.pdf)。
- [EEZ BB3 硬件](https://github.com/eez-open/modular-psu)与[固件](https://github.com/eez-open/modular-psu-firmware)。本板借鉴模块化职责和接口管理思路，采用自己的 20 针接口，不兼容 EEZ DIB 的针脚及供电体系。

完整包包含 `verification/` 下的引脚审查及制造文件回读脚本。发布文件的 SHA-256 清单位于项目根目录；最终 PCB 的单独哈希记录在 `validation/Board-Statistics.json`。
