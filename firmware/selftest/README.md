# PocketLab Main R1 裸板自检 v1

适用本次 HPM6P81IPB1 主板。J3 按现有接线提供 5 V，J8 接 Mac 数据口。保留 Boot ROM 的 CPU、供电和 XPI 设置。无需 TF 卡、显示器、插件或电源板。固件启动后没有 Flash 擦写功能。

[查看实测报告与原始数据](实测报告.md)

## 操作

1. 松开 BOOT，短按 SW1（RST）。固件每次复位都清空本轮计数。RST 接硬件 RESET_N，通过重新启动确认。
2. 等约 3 秒，单独按下并松开 SW3（K1）、SW4（K2）、SW5（K3）、SW2（BOOT），每次约半秒。测试 BOOT 时不要同时按 RST。
3. D1 由 PA09 驱动。以下节奏以 2 秒为一组。

| D1 | 含义 |
| --- | --- |
| 两次短闪 | 程序校验、RAM 抽测、计数器及 USB 控制器初始化已过，等待四个按键。USB 是否成功枚举需看主机 |
| 持续亮至松手 | 检测到按键处于按下状态 |
| 一次长亮约 0.8 秒 | 已记录全部四键各自独立按下及松开 |
| 四次快闪 | 内部测试失败或 USB 控制器初始化超时，查看报告并排查 |
| 持续熄灭或无按键仍常亮 | 无法据此确认完成，检查启动状态、按键和供电 |

## 在 macOS 上读自检

按下文构建固件后，在本目录执行以下命令。

```sh
.venv/bin/python read_board.py --monitor 15
```

脚本匹配 USB 产品名、测试 VID/PID 和固定测试序号，要求只连接一块样板。发送 3 个独立查询，核对回显、序号、运行时间、core 和本地镜像的 CRC。也可打开对应的 /dev/cu.usbmodem…，115200 8N1，置 DTR 读取周期报告。输入一个问号可查询。可选紧跟最多 8 个十六进制大写字符，同一包发送。J7.2 为 3.3 V UART0 TX，115200 8N1，仅启动时输出一行，早于 USB 初始化。

| 字段 | 解释 |
| --- | --- |
| ms / cpu_MHz | 上电自检后运行毫秒数和 CPU0 周期计数与标称 24 MHz 定时器之比，约 10 ms 窗口，四舍五入。未使用外部频率基准 |
| xip_crc32 / xip | 对 0x80003000 起的程序及只读常量区做 CRC32，与镜像偏移 0x1800 的预期值和头中长度核对。整片逐字节核对另由烧录工具完成 |
| dlm16k_err / axi16k_err | 两个独立 16 KiB 窗口的读回错误数。DLM 从 0x00210000 起，AXI 从 0x01210000 起。交替位型及带地址的互补位型各写后读，共四遍 |
| core | 两个 RAM 测试无错误、程序核对通过且 CPU 计数有增长。未覆盖全芯片功能 |
| keys / seen | 当前按下及已单独按下松开的位图，十六进制。K1、K2、K3、BOOT 分别占 1、2、4、8，全部通过为 F，全部松开为 0 |
| K1,K2,K3,BOOT / chords | 独立按放次数和检测到的组合键状态计数。约 20 ms 消抖。K1～K3 为 PD03～05 低有效，BOOT 为 PA02 高有效 |
| DETn_AB / FAULTn / SD_DETn | PC18、PC19、PC21 及 PD10 的实际电平。仅感测，不会尝试访问卡或插件 |
| SCL_SDA_A,B,UI | 依次为 PA18/19、PB13/12、PD08/09 的输入电平。空闲预期 11,11,11。两根线上拉到同一电平无法排除互相短接 |
| usb_cfg / usb_err / q / echo | 已配置标志、控制器或传输错误计数、收到的查询数和最近的查询码。只检测当前连接下的全速通信 |
| skip | 未测试 TF 读写、插件功能、电源板和屏幕。没有通过固件测量电源轨电压 |

## 工程与复查

- selftest.c 和 usb.inc 为固件，xip.ld 为链接布局。selftest.bin 为 32 KiB，文件开头对应 XPI0 偏移零，配置在 0x400，启动头在 0x1000，入口在 0x80003000。selftest.elf 供调试。
- `evidence/flash.txt` 保存烧录前后的全片哈希。公开的工具使用本地构建的两个镜像推导预期整片内容，并核对实测哈希。写入范围为 0x80000400～0x80007FFF。没有改写 OTP 或保护设置。
- verify.py 在 Unicorn 执行编译后的 RV32 代码，跳过模拟器缺失的缓存控制 CSR，模拟外设寄存器和 USB 主机请求。无法模拟实际 USB 电气特性和 DMA 时序。
- 在本目录离线重建并检查可执行以下命令。安装工具额外需要 macOS 与 Homebrew hidapi。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python ../blink/build.py
.venv/bin/python build.py
.venv/bin/python verify.py
.venv/bin/python check_run.py
.venv/bin/python -B tools/install.py --offline
```

## 从 Blink 切换和回退

空白主板先使用 [Blink](../blink/) 完成首次烧录。已有 Blink 的主板使用 `--from-blink` 写入自检程序，需要恢复 Blink 时使用 `--restore-blink`。

保持 J3 和 USB 连接，按住 BOOT，按下并松开 RST，再松开 BOOT。只接此目标板，在本目录运行 `.venv/bin/python -B tools/install.py --from-blink`。确认全片读回一致后，松开 BOOT，单按 RST。反向操作用 `--restore-blink`。两个操作都会比对整片前置快照及镜像哈希，仅允许这两个已知版本互换。每次生成独立的 readback-日期-时间.bin，仅在本地保留。

[USB 标识 1209/0001](https://pid.codes/1209/0001/) 是共享的私人测试编号，仅限样机内部测试。对外分发或生产前须更换为自己的有效编号以及独立序列号。

硬件实现参考 [先楫 HPM6P81 启动头与内存布局](https://github.com/hpmicro/hpm_sdk/tree/main/soc/HPM6P00/HPM6P81)、[USB 驱动](https://github.com/hpmicro/hpm_sdk/blob/main/drivers/src/hpm_usb_drv.c) 及 [USB 设备层](https://github.com/hpmicro/hpm_sdk/blob/main/components/usb/device/hpm_usb_device.c)。下载工具参考 [hpm_isp 0.5.0](https://docs.rs/crate/hpm_isp/0.5.0/source/src/) 的 HID 协议，附上游 MIT 许可。
