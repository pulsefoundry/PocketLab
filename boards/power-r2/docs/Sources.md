# 型号与引脚参考

2026-12-10 核对新器件；保留原充电/升压部分的既有审查资料。以完整型号、厂家手册中的引脚表和封装顶视图为准。

- [STUSB4500L 数据手册](https://www.st.com/resource/en/datasheet/stusb4500l.pdf)：引脚表、CC 标志工作电压、默认配置、QFN24 封装。U1 使用 KiCad QFN24 4×4/0.5 mm，中心铜盘 2.6×2.6 mm，外围焊盘带外伸焊接空间；不是 1.6 mm 小封装。
- [Si4477DY](https://www.vishay.com/docs/64829/si4477dy.pdf)：SO-8 顶视图、源漏方向、−2.5 V 栅压下最大导通电阻。
- [Si4838BDY](https://www.vishay.com/docs/68964/si4838bd.pdf)：SO-8 顶视图、2.5 V 栅压下 3.2 mΩ 最大导通电阻。
- [S-8261 系列](https://www.ablic.com/en/doc/datasheet/battery_protection/S8261_E.pdf)：ABM 行的阈值、SOT-23-6 引脚和 DP 悬空要求；G/S/U 环保后缀不要与功能序列混淆。
- [AP2101/AP2111 数据手册](https://www.diodes.com/datasheet/download/AP2101.pdf)：SO-8 引脚、AP2111 有源高 EN、NC 接 OUT 建议、限流和温升参数。引用的 θJA 基于手册参考板。
- [BAT54LT1G](https://www.onsemi.com/download/data-sheet/pdf/bat54lt1-d.pdf)：1 阳极、2 NC、3 阴极。
- [BZX84 系列](https://assets.nexperia.com/documents/data-sheet/BZX84_SER.pdf)：1 阳极、2 NC、3 阴极；选 3.3 V 型号。
- [BQ25895](https://www.ti.com/lit/ds/symlink/bq25895.pdf)、[TPS61088](https://www.ti.com/product/TPS61088)、[LTC2950](https://www.analog.com/media/en/technical-documentation/data-sheets/295012fd.pdf)：保留电路的引脚、功能及模型依据。
- [TI TPS61088 模型](https://www.ti.com/lit/zip/slvmau6a)：既有模型适配与收敛记录保存在 simulation 中。
- [STUSB4500LQTR 检索 C506650](https://www.lcsc.com/product-detail/C506650.html)、[Si4838BDY 检索 C3289725](https://www.lcsc.com/product-detail/C3289725.html)、[AP2111SG-13 检索 C151559](https://www.lcsc.com/product-detail/C151559.html)。这些链接不代表实时库存承诺。
