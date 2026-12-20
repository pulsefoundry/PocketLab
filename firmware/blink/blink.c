/* PocketLab Main R1, HPM6P81IPB1, CPU0. No CRT, no global RAM state.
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

static void banner(void)
{
    /* Estimate CPU0 MHz over 10 ms, without modifying its clock. */
    uint32_t t = MTIME_LO, c = cycles();
    while (MTIME_LO - t < 240000u) { }
    uint32_t mhz = (cycles()-c+5000u)/10000u;
    char digits[4];
    digits[0] = '0' + (mhz/100)%10;
    digits[1] = '0' + (mhz/10)%10;
    digits[2] = '0' + mhz%10;
    digits[3] = 0;
    send_text("PocketLab R1  HPM6P81  CPU0 ~");
    send_text(digits);
    send_text(" MHz  PA09 blink 1 Hz\r\n");
}

__attribute__((noreturn)) void run(void)
{
    led_init();
    enable_resource(261);           /* MCHTMR0 */
    clock_24mhz(1);
    uart_init();
    uint32_t t = MTIME_LO;
    for (unsigned phase = 0;; phase++) {
        if ((phase & 7u)==0) banner();
        while ((uint32_t)(MTIME_LO - t) < HALF_SECOND) { }
        t += HALF_SECOND;
        REG(GPIO0 + 0x10c) = LED_MASK;  /* PA09 only */
    }
}
