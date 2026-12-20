# PocketLab R1 点灯自检

2026-12-20，主板 HPM6P81IPB1。通过 Mac 上的 Boot ROM Open (34b7:0007) USB HID 接口烧入。整片 1 MiB 写后读回与预期逐字节一致。单按 SW1 复位后，使用者现场确认 D1 按亮半秒、灭半秒的节奏持续闪烁。

## 板上行为

- D1 由 U1 第 8 脚 PA09 通过 R13 驱动，高电平亮。MCHTMR0 使用 24 MHz 时钟，每 12,000,000 个计数翻转一次。保留启动 ROM 的 CPU 主频和 DCDC 设置。
- J7 第 2 脚输出 UART0 TX，3.3 V 逻辑，115200 8N1。上电及此后约每 4 秒报告板名、编译目标和基于周期计数器估算的 CPU0 频率。串口已做模拟测试，未用外部串口适配器实测。
- 本程序没有 USB 应用接口。正常启动后 Mac 上的 Boot ROM Open 会消失。若要重新进入下载模式，保持 J3 稳压 5 V 供电，连接 USB 数据线，按住 SW2（BOOT），短按并松开 SW1（RST），再松开 SW2。
- 本次未修改 OTP、启动熔丝或保护配置。模块、屏幕、SD 和高频性能尚未测试。

## 文件

- `blink.c` 和 `xip.ld` 为固件源码及链接脚本。`blink.elf` 的入口为 0x80003000。
- `blink.bin` 为 16 KiB 完整镜像，文件首字节对应 XPI0 偏移 0。NOR 配置位于 0x400，启动头位于 0x1000，程序位于 0x3000。不要把完整文件再偏移 0x400。
- `evidence/flash.log` 记录本次烧录及整片读回摘要，原片为空白。写入请求覆盖 0x80000400 至 0x80003FFF。该目录还包括本次编译、模拟及回读日志。
- `check_readback.py` 将重建的预期镜像摘要与实测读回日志做离线比对。`verify.py` 用 Unicorn 跑 RV32 机器码，模拟 GPIO、时钟、定时器和 UART 寄存器，覆盖定时器回绕和串口无响应。

## 复现

在此目录使用 Python 3 执行以下命令即可重新编译并离线测试，无需连接设备。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
.venv/bin/python verify.py
.venv/bin/python check_readback.py
```

## 在另一块同版空白主板上烧录

本机使用 macOS 及 Homebrew 的 hidapi。先按上文构建固件，只连接一块同型号主板并进入 ISP 模式，确认目标无误后，可用 `python3 install_blink.py --program-blank`。该脚本只接受本次校验过的镜像和全片空白的目标，遇到已有固件的主板会停止。写入后会自动读回整片到 latest-readback.bin 并校验。成功后松开 BOOT，按一下 SW1。已经点亮的这块无需再烧录。

## 参考

- [先楫 HPM6P81 启动头](https://github.com/hpmicro/hpm_sdk/blob/main/soc/HPM6P00/HPM6P81/boot/hpm_bootheader.c)、[Flash XIP 布局](https://github.com/hpmicro/hpm_sdk/blob/main/soc/HPM6P00/HPM6P81/toolchains/gcc/flash_xip.ld)、[Group 2 配置](https://github.com/hpmicro/hpm_sdk/blob/main/boards/hpm6p00evk/board.c)。
- [hpm_isp 0.5.0](https://docs.rs/crate/hpm_isp/0.5.0/source/src/) 的 HID 协议实现作为参考。此处的 Python 工具适配了本板 0x0007 产品 ID，附上游 MIT 许可。
