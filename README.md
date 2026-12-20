# PocketLab

**一台可以放进背包的模块化仪器。** 主板负责交互、存储和通信，两条短排线连接可更换的功能板。第一批插件面向户外使用，分别用于 GPS 定位和离线资料检索。

*Portable modular instrument built around the HPM6P81 RISC-V MCU. KiCad hardware, manufacturing files, bare-metal firmware and first-board test results.*

<p align="center">
  <a href="boards/main-r1/docs/main-r1-assembled.jpg?raw=1"><img src="boards/main-r1/docs/main-r1-assembled.jpg" width="760" alt="PocketLab R1 首块主板实拍，顶部为 A、B 两个插件槽，右侧为 microSD 卡座，右下角为 USB-C 数据口"></a>
</p>

<p align="center">PocketLab R1 首板实拍 · 80 × 100 mm · <a href="boards/main-r1/docs/Assembly-Top.svg">对照装配位号图</a></p>

## 第一块主板已经运行

HPM6P81IPB1 从内置 Flash 启动。自检程序通过 USB CDC 向 Mac 报告运行状态，D1 绿灯提示按键测试进度。K1、K2、K3 和 BOOT 各自按下并松开后，双闪变为一次长亮。

| 首板实测 | 结果 |
| --- | --- |
| CPU0 | 按片内时钟计数估算约 500 MHz |
| Flash | 烧录后读回 1 MiB，逐字节比对零差异 |
| RAM | DLM 与 AXI SRAM 各抽测 16 KiB，错误数均为零 |
| USB 数据口 | macOS 识别全速 CDC，24 次独立查询全部回显匹配 |
| 按键 | 4 个按键均检测到独立按下和释放，RST 复位后能启动应用 |

[实测报告](firmware/selftest/实测报告.md) · [原始串口记录](firmware/selftest/evidence/) · [主板引脚分配](boards/main-r1/firmware/pinmap.json) · [连接器定义](boards/main-r1/docs/Connector-Pinout.csv)

## 主板 R1 原理图

点击下方预览可放大查看单页，也可以打开[完整原理图（3 页 PDF）](boards/main-r1/docs/Schematic.pdf)或 [KiCad 源工程](boards/main-r1/hardware/)。

| 01 · 主控与时钟 | 02 · 电源与保护 | 03 · 插槽与外设 |
| :---: | :---: | :---: |
| [![主控、晶振与复位电路](boards/main-r1/docs/schematic-mcu.png)](boards/main-r1/docs/schematic-mcu.png?raw=1) | [![主板稳压与双槽限流电路](boards/main-r1/docs/schematic-power.png)](boards/main-r1/docs/schematic-power.png?raw=1) | [![插件槽及显示、存储和 USB 接口](boards/main-r1/docs/schematic-io.png)](boards/main-r1/docs/schematic-io.png?raw=1) |
| HPM6P81、24 MHz 晶振、启动与复位 | 5 V 输入、3.3 V 稳压、插槽限流 | 双插件槽、LCD、microSD、USB-C |

## 硬件

每份工程的 `hardware/` 目录包含 KiCad 10 原理图、PCB 和本地库。`manufacturing/` 目录提供对应版本的 Gerber、设计 BOM 和贴片坐标。

| 工程 | 外形及层数 | 样机进度 | 文件 |
| --- | --- | --- | --- |
| [主板 R1](boards/main-r1/) | 80 × 100 mm · 4 层 | 已装配，基础自检通过 | [原理图](boards/main-r1/docs/Schematic.pdf) · [Gerber](boards/main-r1/manufacturing/PocketLab-Main-R1-Gerber.zip) |
| [GPS + 知识库拼板 R1](boards/gps-kb-panel-r1/) | 74 × 44 mm · 2 层 | 首批裸板已打样，待装配 | [原理图](boards/gps-kb-panel-r1/docs/Schematic.pdf) · [Gerber](boards/gps-kb-panel-r1/manufacturing/PocketLab-GPS-KB-Panel-R1-Gerber.zip) |
| [独立电源板 R2](boards/power-r2/) | 80 × 64 mm · 2 层 | 已打样，待装配和实测 | [原理图](boards/power-r2/docs/Schematic.pdf) · [Gerber](boards/power-r2/manufacturing/PocketLab-Power-R2-Gerber.zip) |
| [GPS 转接板 R1](boards/gps-r1/) | 36 × 44 mm · 2 层 | 单板制板选项，需外接 GNSS 接收板 | [原理图](boards/gps-r1/docs/Schematic.pdf) · [Gerber](boards/gps-r1/manufacturing/PocketLab-GPS-R1-Gerber.zip) |
| [离线知识库 R1](boards/kb-r1/) | 36 × 44 mm · 2 层 | 单板制板选项，使用独立 microSD | [原理图](boards/kb-r1/docs/Schematic.pdf) · [Gerber](boards/kb-r1/manufacturing/PocketLab-KB-R1-Gerber.zip) |

两块插件可选拼板或单独制作。拼板有独立的位号、BOM 和坐标，使用时请按[分板说明](boards/gps-kb-panel-r1/docs/Manufacturing-and-Depanel.md)操作。五份制造包的 SHA-256 见 [GERBERS.sha256](GERBERS.sha256)。

<details>
<summary>展开查看主板 R1 和 GPS / 知识库拼板 R1 的顶层 Gerber 预览</summary>

<p align="center">
  <img src="boards/main-r1/docs/Gerber-top.svg" width="300" alt="PocketLab 主板 R1 顶层 Gerber 预览">
  <img src="boards/gps-kb-panel-r1/docs/Gerber-top.png" width="360" alt="左侧为知识库，右侧为 GPS 的双模块拼板">
</p>

<p align="center">两张预览图的比例不同。</p>
</details>

### 连接和验证范围

- 主板 J3 使用稳压 5 V，1、3 脚接正，2、4 脚接地。J8 USB-C 仅用于数据和 VBUS 检测。电池组不可直接接到 J3。
- 两个模块槽使用 2 × 10、2.54 mm 简牛与短 FC-20 直通排线。供电 5 V，逻辑 3.3 V。更换插件前关机断电。主板提供独立 SPI、UART 和 I²C 总线，详见[模块识别与通信约定](boards/gps-kb-panel-r1/Module-ID-and-Firmware.md)。
- **电源板 R2 仍处于工程样机阶段。** 设计面向两节 18650 组成的 1S2P 电池组。充电、保护动作、温升与整机负载能力都待验证。5 V / 2 A 为内部供电设计目标。参见[电源板审查记录](boards/power-r2/docs/Review.md)。
- 尚待验证主板 TF 卡读写、屏幕、插件通信及电池供电。GPS 定位、资料检索和阅读程序尚未实现。当前的空闲电平检查无法确认插槽通信或焊点之间的绝缘。

## 固件与复现

[Blink](firmware/blink/) 用于首次启动，[SelfTest](firmware/selftest/) 提供 RAM 抽测、运行时程序校验、按键检测和 USB CDC。以下命令在仓库根目录执行，只构建和复核结果，无需连接硬件。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r firmware/selftest/requirements.txt
.venv/bin/python firmware/blink/build.py
.venv/bin/python firmware/blink/verify.py
.venv/bin/python firmware/blink/check_readback.py
.venv/bin/python firmware/selftest/build.py
.venv/bin/python firmware/selftest/verify.py
.venv/bin/python firmware/selftest/check_run.py
.venv/bin/python firmware/selftest/tools/install.py --offline
```

安装依赖需要联网。复核脚本会模拟 RV32 机器码、检查已存的串口记录，并将预期全片哈希与实测日志比较。实板烧录流程见各固件目录。USB 使用[私人测试标识 1209/0001](https://pid.codes/1209/0001/)，仅供内部实验，生产或分发设备前需替换。

## 来源

模块化设计受 [EEZ Bench Box 3](https://github.com/eez-open/modular-psu) 启发。PocketLab 使用自定义电源和引脚分配，与 EEZ DIB 模块不兼容。

固件实现参考 [HPM SDK](https://github.com/hpmicro/hpm_sdk) 和 [hpm_isp](https://docs.rs/crate/hpm_isp/0.5.0/source/src/)。KiCad 库来源与许可见各工程的 `hardware/libraries/`，下载工具保留[上游许可](firmware/selftest/LICENSE-hpm_isp.txt)。项目原创部分暂未指定开源许可证。
