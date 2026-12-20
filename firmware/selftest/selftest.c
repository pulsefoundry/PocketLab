/* PocketLab Main R1, HPM6P81IPB1, CPU0. Standalone self-test.
 * Register addresses checked against hpm_sdk/soc/HPM6P00/{HPM6P81,ip}.
 * Keep the Boot ROM's CPU, PLL, DCDC, and XPI settings intact.
 */
#include <stdint.h>
#define REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define SYSCTL      0xf4000000u
#define GPIO0       0xf00d0000u
#define GPIOM       0xf00d8000u
#define IOC         0xf4040000u
#define UART0       0xf0040000u
#define MTIME_LO    REG(0xe6000000u)
#define LED_MASK    (1u << 9)
#define HALF_SECOND 12000000u
#define IOC_FUNC(pin) REG(IOC + 8u*(pin))
#define BUSY        (1u << 30)

__asm__(".section .start,\"ax\",@progbits\n"
        ".globl _start\n"
        ".balign 8\n"
        "_start:\n"
        "csrw mstatus, zero\n"
        "csrw mie, zero\n"
        "csrci 0x7ca, 2\n"     /* No D-cache for AXI USB DMA */
        "li sp, 0x00220000\n"   /* top of 128 KiB CPU0 DLM */
        "j run\n"
        ".text\n");

static void enable_resource(unsigned id)
{
    unsigned n = id - 256u;
    REG(SYSCTL + 0x804 + 16*(n/32)) = 1u << (n%32);
    while (REG(SYSCTL + 4*id) & BUSY) { }
}

static void clock_24mhz(unsigned node)
{
    /* mux 0 = OSC24M, divider field 0 = divide by one. */
    volatile uint32_t *clk = &REG(SYSCTL + 0x1800 + 4*node);
    *clk &= ~0x7ffu;
    while (*clk & BUSY) { }
}

static void led_init(void)
{
    REG(SYSCTL + 0x904) = 1;         /* CPU0 uses peripheral group 0 */
    enable_resource(256);            /* AHBP */
    enable_resource(292);            /* GPIO */
    REG(GPIOM + 9*4) = 0;            /* PA09 to GPIO0 */
    REG(GPIO0 + 0x104) = LED_MASK;   /* DO.SET, active high through R13 */
    REG(GPIO0 + 0x204) = LED_MASK;   /* OE.SET */
    IOC_FUNC(9) = 0;                 /* GPIO_A_09 */
}

static void uart_init(void)
{
    enable_resource(276);
    clock_24mhz(20);
    REG(UART0 + 0x2c) = 0x83;        /* DLAB=1 */
    REG(UART0 + 0x14) = 16;
    REG(UART0 + 0x20) = 13;          /* 24 MHz / 16 / 13 = 115384.6 */
    REG(UART0 + 0x24) = 0;
    REG(UART0 + 0x2c) = 3;           /* 8N1 */
    REG(UART0 + 0x24) = 0;           /* interrupts off */
    REG(UART0 + 0x30) = 0;           /* no hardware flow control */
    IOC_FUNC(0) = 2;                 /* J7.2 = PA00 / UART0 TX */
}

static void send_text(const char *s)
{
    while (*s) {
        uint32_t t = MTIME_LO;
        while (!(REG(UART0 + 0x34) & 0x20)) {
            if (MTIME_LO-t >= 24000u) return;
        }
        REG(UART0 + 0x20) = (unsigned char)*s++;
    }
}

static inline uint32_t cycles(void)
{
    uint32_t v;
    __asm__ volatile("csrr %0, mcycle" : "=r"(v) :: "memory");
    return v;
}

#include "usb.inc"
#define DI(bank) REG(GPIO0+16u*(bank))
static void input(unsigned bank, unsigned bit)
{
    unsigned pin=bank*32u+bit;
    REG(GPIO0+0x208+16*bank)=1u<<bit; /* high impedance BEFORE mux change */
    REG(GPIOM+4*pin)=0;
    REG(IOC+8*pin+4)&=~0x20000u;      /* use the PCB's external resistors */
    IOC_FUNC(pin)=0;
}
static void input_init(void)
{
    input(0,2);                              /* SW2, active high */
    input(3,3); input(3,4); input(3,5);     /* SW3..5, active low */
    input(3,10);                             /* TF detect only */
    input(2,18); input(2,19); input(2,21);  /* A/B detect, common fault */
    input(0,18); input(0,19);                /* A SCL, SDA */
    input(1,13); input(1,12);                /* B SCL, SDA */
    input(3,8); input(3,9);                  /* UI SCL, SDA */
}
static unsigned raw_keys(void)
{
    return ((~DI(3)>>3)&7u)|((DI(0)&4u)<<1);
}
static unsigned keys, ready, candidate, held_ms[4], armed, seen, counts[4], chords;
static void sample_keys(void)
{
    unsigned r=raw_keys(), old=keys;
    for (unsigned i=0;i<4;i++) {
        unsigned m=1u<<i;
        if ((r^candidate)&m) { candidate^=m; held_ms[i]=0; }
        else if (held_ms[i]<20 && ++held_ms[i]==20) {
            if (r&m) keys|=m;
            else keys&=~m;
            ready|=m;
        }
    }
    if (old==keys) return;
    if (keys && (keys&(keys-1))) { ++chords; armed=0; }
    else if (old==0 && ready==15 && keys) armed=keys;
    else if (keys==0 && armed && old==armed) {
        for (unsigned i=0;i<4;i++) if (armed==(1u<<i)) counts[i]++;
        seen|=armed;
        armed=0;
    } else armed=0;
    if (dtr) report_due=1;
}
static unsigned ram_test(volatile uint32_t *p)
{
    /* Four full write/read passes. Scratch regions never overlap stack, BSS or DMA. */
    unsigned faults=0;
    for (unsigned k=0;k<4;k++) {
        uint32_t mask=(k&1)?0x55555555u:0xaaaaaaaau;
        for (unsigned i=0;i<4096;i++) p[i]=mask^(k>=2?(uint32_t)&p[i]:0u);
        SYNC();
        for (unsigned i=0;i<4096;i++) {
            uint32_t expect=mask^(k>=2?(uint32_t)&p[i]:0u);
            if (p[i]!=expect) ++faults;
        }
    }
    return faults;
}
extern uint8_t __end_xip[];
extern uint32_t __bss[], __bss_end[];
static unsigned crc, xip_ok, dlm_errors, axi_errors, mhz, uptime;
static void startup_tests(void)
{
    uint32_t t=MTIME_LO,c=cycles(),dt;
    do { dt=MTIME_LO-t; } while (dt<240000u);
    unsigned us=dt/24;
    mhz=(cycles()-c+us/2)/us;
    dlm_errors=ram_test((volatile uint32_t *)0x00210000);
    axi_errors=ram_test((volatile uint32_t *)0x01210000);
    uint32_t x=~0u;
    for (uintptr_t a=0x80003000;a<(uintptr_t)__end_xip;a++) {
        x^=*(volatile const uint8_t *)a;
        for (unsigned i=0;i<8;i++) x=(x>>1)^((0u-(x&1u))&0xedb88320u);
    }
    crc=~x;
    xip_ok=crc==REG(0x80001800) && REG(0x80001014)==(uintptr_t)__end_xip-0x80003000;
}
static int core_ok(void) { return xip_ok && !dlm_errors && !axi_errors && mhz; }
static char message[640];
static unsigned pos;
static void emit(char ch) { if (pos<sizeof(message)-1) message[pos++]=ch; }
static void str(const char *s) { while (*s) emit(*s++); }
static void dec(unsigned v) {
    char buf[10];
    unsigned len=0;
    do { buf[len++]='0'+v%10; v/=10; } while (v);
    while (len) emit(buf[--len]);
}
static void hex(unsigned v, unsigned digits) {
    while (digits) emit("0123456789ABCDEF"[(v>>(4*--digits))&15]);
}
static void pin(unsigned port, unsigned bit) { emit('0'+((DI(port)>>bit)&1)); }
static void report(void)
{
    pos=0;
    str("PLR1/v1 ms="); dec(uptime);
    str(" cpu_MHz="); dec(mhz);
    str(" xip_crc32="); hex(crc,8);
    str(" xip="); str(xip_ok?"OK":"FAIL");
    str(" dlm16k_err="); dec(dlm_errors);
    str(" axi16k_err="); dec(axi_errors);
    str(" core="); str(core_ok()?"OK":"FAIL");
    str(" keys="); hex(keys,1);
    str(" seen="); hex(seen,1);
    str(" K1,K2,K3,BOOT=");
    for (unsigned i=0;i<4;i++) { if (i) emit(','); dec(counts[i]); }
    str(" chords="); dec(chords);
    str(" DETn_AB="); pin(2,18); pin(2,19);
    str(" FAULTn="); pin(2,21);
    str(" SD_DETn="); pin(3,10);
    str(" SCL_SDA_A,B,UI="); pin(0,18); pin(0,19); emit(',');
    pin(1,13); pin(1,12); emit(','); pin(3,8); pin(3,9);
    str(" skip=TF,slots,power,LCD usb_cfg="); dec(configured);
    str(" usb_err="); dec(usb_errors);
    str(" q="); dec(queries); str(" echo="); str(echo_id); str("\r\n");
    message[pos]=0;
}
static void show_led(void)
{
    unsigned t=uptime%2000;
    unsigned on=(!core_ok() || !usb_up)?(t<800 && (t%200)<100):
        keys?1:seen==15?(t<800):(t<120 || (t>=260 && t<380));
    REG(GPIO0+(on?0x104:0x108))=LED_MASK;
}
__attribute__((noreturn)) void run(void)
{
    for (uintptr_t a=(uintptr_t)__bss;a<(uintptr_t)__bss_end;a+=4) REG(a)=0;
    led_init();
    enable_resource(261);
    clock_24mhz(1);
    enable_resource(257); enable_resource(258); enable_resource(336);
    uart_init();
    input_init();
    startup_tests();
    report();
    send_text(message);                 /* J7.2 once, before attaching USB */
    usb_up=usb_init();
    uint32_t t=MTIME_LO;
    for (;;) {
        if (usb_up) usb_poll();
        uint32_t now=MTIME_LO;
        unsigned elapsed=(now-t)/24000u;
        if (elapsed) {
            t+=elapsed*24000u;
            uptime+=elapsed;
            sample_keys();
            show_led();
            if (dtr && uptime%1000<elapsed) report_due=1;
        }
        if (usb_up && configured && report_due && !tx_busy) {
            report_due=0;
            report();
            usb_send(message);
        }
    }
}
