/* Polled HPM6P81 USB0 full-speed CDC ACM, one dTD per active direction.
 * Hardware reference: hpm_sdk drivers/src/hpm_usb_drv.c, soc/HPM6P00/ip.
 * VID/PID 1209:0001 is a shared, non-unique PRIVATE TEST ONLY identifier
 * (pid.codes/1209/0001). Replace before distribution or manufacture. */
#define USB(o)  REG(0xf1420000u+(o))
#define CMD     USB(0x140)
#define STS     USB(0x144)
#define SETUP   USB(0x1ac)
#define PRIME   USB(0x1b0)
#define FLUSH   USB(0x1b4)
#define DONE    USB(0x1bc)
#define CTRL(n) USB(0x1c0+4u*(n))
#define OTG     USB(0x200)
#define PHY0    USB(0x210)
#define PHY1    USB(0x214)
#define SYNC() __asm__ volatile("fence iorw,iorw" ::: "memory")
#define IMASK(n) (0x10000u << (n))
#define OMASK(n) (1u << (n))
#define EP0BITS (IMASK(0)|OMASK(0))
#define DATABITS (IMASK(1)|IMASK(2)|OMASK(2))
#define DMA_BASE 0x01200000u
typedef struct {
    uint32_t qh[32][16];
    uint32_t td[6][8];
    uint8_t control[128], rx[64], tx[768];
} usb_dma_t;
_Static_assert(sizeof(usb_dma_t)<=4096,"DMA spans pages");
#define DMA ((volatile usb_dma_t *)DMA_BASE)
static const uint8_t device[] = {
    18,1,0,2, 2,0,0,64, 0x09,0x12,1,0, 0,1, 1,2,3,1
};
static const uint8_t config[] = {
    9,2,67,0,2,1,0,0xc0,1,      /* self powered */
    9,4,0,0,1,2,2,1,0,           /* control */
    5,0x24,0,0x10,1,
    5,0x24,1,0,1,
    4,0x24,2,2,
    5,0x24,6,0,1,
    7,5,0x81,3,16,0,16,
    9,4,1,0,2,10,0,0,0,          /* data */
    7,5,2,2,64,0,0, 7,5,0x82,2,64,0,0
};
_Static_assert(sizeof(config)==67,"configuration total length");
static const uint8_t default_line[7]={0,0xc2,1,0,0,0,8};
static uint8_t line[7];
static unsigned configured, dtr, tx_busy, report_due, usb_errors, queries, usb_up;
static char echo_id[9];
enum { IDLE, READ_DATA, WRITE_LINE, STATUS_IN, STATUS_OUT };
static unsigned ctrl_state;
static void delay_us(unsigned us) {
    uint32_t t=MTIME_LO;
    while (MTIME_LO-t < us*24u) {}
}
static int wait_bits(volatile uint32_t *r, unsigned mask, unsigned value) {
    uint32_t t=MTIME_LO;
    while ((*r & mask)!=value) {
        if (MTIME_LO-t >= 240000u) { ++usb_errors; return 0; }
    }
    return 1;
}
static void prime(unsigned i, volatile uint8_t *buf, unsigned n) {
    volatile uint32_t *td=DMA->td[i], *qh=DMA->qh[i];
    td[0]=1;
    td[1]=(n<<16)|0x8080u;   /* active, interrupt on completion */
    td[2]=(uintptr_t)buf;    /* all buffers entirely inside one page */
    qh[3]=0;
    qh[2]=(uintptr_t)td;
    SYNC();
    PRIME=1u<<((i>>1)+16*(i&1));
}
static int flush_eps(unsigned mask) {
    if (!wait_bits(&PRIME,mask,0)) return 0;
    FLUSH=mask;
    if (!wait_bits(&FLUSH,mask,0)) return 0;
    DONE=mask;
    SYNC();
    return 1;
}
static int usb_reset(void) {
    configured=dtr=tx_busy=ctrl_state=0;
    for (unsigned i=1;i<16;i++) CTRL(i)=0x00080008;
    USB(0x178)=USB(0x178);
    USB(0x17c)=0;
    SETUP=SETUP;
    if (!flush_eps(~0u)) return 0;
    for (unsigned i=0;i<sizeof(usb_dma_t);i+=4) REG(DMA_BASE+i)=0;
    for (unsigned i=0;i<6;i++) {
        DMA->qh[i][0]=(1u<<29)|((i==3?16u:64u)<<16)|(i==0?0x8000u:0);
        DMA->qh[i][2]=1;
    }
    for (unsigned i=0;i<7;i++) line[i]=default_line[i];
    SYNC();
    return 1;
}
static int usb_init(void) {
    enable_resource(340);
    IOC_FUNC(96)=0x100; IOC_FUNC(97)=0x100; /* J8 PD00/01, no host power pins */
    PHY1&=~2u;
    PHY1&=~0x100000u;
    OTG|=0x800;
    delay_us(5);
    OTG&=~0x1000u;
    if (!wait_bits(&OTG,0x800,0x800)) return 0;
    delay_us(1000);
    PHY0&=~0x1000e0u;
    OTG|=0x1000;
    delay_us(5);
    OTG&=~0x800u;
    OTG&=~0x2000000u;
    USB(0x224)|=0x80000000u;
    if (!wait_bits(&USB(0x224),0x80000000u,0x80000000u)) return 0;
    PHY0|=0x800;
    PHY1|=0x100000;
    USB(0x148)=0;
    CMD&=~1u;
    CMD|=2;
    if (!wait_bits(&CMD,2,0)) return 0;
    USB(0x1a8)=2;
    USB(0x1a8)=10;        /* device, setup tripwire, little endian */
    USB(0x184)=(USB(0x184)&~0x30000000u)|0x1000000u;
    CMD&=~0xff0000u;
    USB(0x1a4)|=1;
    USB(0x158)=DMA_BASE;
    if (!usb_reset()) return 0;
    STS=STS;
    CMD|=1;
    return 1;
}
static void control_in(unsigned n, unsigned want) {
    ctrl_state=READ_DATA;
    prime(1,DMA->control,n<want?n:want);
}
static void ack(void) {
    ctrl_state=STATUS_IN;
    prime(1,DMA->control,0);
}
static void stall(void) {
    ctrl_state=IDLE;
    CTRL(0)|=0x10001;
}
static void descriptor(unsigned val,unsigned want) {
    volatile uint8_t *b=DMA->control;
    const uint8_t *src;
    unsigned n;
    if (val==0x100) { src=device; n=sizeof(device); }
    else if (val==0x200) { src=config; n=sizeof(config); }
    else if (val>=0x300 && val<=0x303) {
        b[1]=3;
        if (val==0x300) { b[2]=9; b[3]=4; n=4; }
        else {
            const char *s=val==0x301?"PocketLab":val==0x302?"PocketLab R1 SelfTest":"PLR1TEST01";
            n=2;
            while (*s && n<62) { b[n++]=*s++; b[n++]=0; }
        }
        b[0]=n;
        control_in(n,want);
        return;
    } else { stall(); return; }
    for (unsigned i=0;i<n;i++) b[i]=src[i];
    control_in(n,want);
}
static void handle_setup(void) {
    uint32_t a,b;
    SETUP=1;
    unsigned limit=16;
    do {
        if (!--limit) { ++usb_errors; return; }
        CMD|=0x2000;
        SYNC();
        a=DMA->qh[0][10]; b=DMA->qh[0][11];
        SYNC();
    } while (!(CMD&0x2000));
    CMD&=~0x2000u;
    if (!flush_eps(EP0BITS)) { stall(); return; }
    CTRL(0)&=~0x10001u;
    ctrl_state=IDLE;
    unsigned val=a>>16, idx=b&65535u, want=b>>16;
    volatile uint8_t *buf=DMA->control;
    switch (a&0xffffu) {  /* bRequest : bmRequestType */
    case 0x0680: descriptor(val,want); return;
    case 0x0500:
        if (val>127 || want) break;
        USB(0x154)=(val<<25)|0x1000000u;
        ack(); return;
    case 0x0900:
        if (val>1 || want || !flush_eps(DATABITS)) break;
        configured=val; tx_busy=dtr=0;
        CTRL(1)=val?0x00cc0008:0x00080008;
        CTRL(2)=val?0x00c800c8:0x00080008;
        if (val) prime(4,DMA->rx,64);
        ack(); return;
    case 0x0880: buf[0]=configured; control_in(1,want); return;
    case 0x0080: case 0x0081: case 0x0082:
        buf[0]=(a&255)==128; buf[1]=0;
        control_in(2,want); return;
    case 0x0a81: buf[0]=0; control_in(1,want); return;
    case 0x0b01: if (val==0 && idx<2 && !want) { ack(); return; } break;
    case 0x0102:
        if (!want && val==0 && (idx==0x81 || idx==2 || idx==0x82)) {
            unsigned sh=(idx&128)?16:0;
            CTRL(idx&15)=(CTRL(idx&15)&~(1u<<sh))|(0x40u<<sh);
            ack(); return;
        }
        break;
    case 0x2021:
        if (idx || want!=7) break;
        ctrl_state=WRITE_LINE;
        prime(0,buf,7); return;
    case 0x21a1:
        for (unsigned i=0;i<7;i++) buf[i]=line[i];
        control_in(7,want); return;
    case 0x2221:
        if (idx || want) break;
        dtr=val&1;
        report_due=dtr;
        ack(); return;
    default: break;
    }
    stall();
}
static void got_request(void) {
    unsigned token=DMA->td[4][1], left=(token>>16)&32767;
    if ((token&0xe8) || left>64) { ++usb_errors; return; }
    if (left==64 || DMA->rx[0]!='?') return;
    unsigned k=0;
    while (k<8 && k+1<64-left) {
        unsigned c=DMA->rx[k+1];
        if (!((c>='A' && c<='F') || (c>='0' && c<='9'))) break;
        echo_id[k++]=c;
    }
    echo_id[k]=0;
    ++queries;
    report_due=1;
}
static void usb_poll(void) {
    uint32_t s=STS;
    if (s) STS=s;
    if (s&0x40) { usb_up=usb_reset(); return; }
    if (s&2) ++usb_errors;
    uint32_t done=DONE;
    if (done) DONE=done;
    SYNC();
    if (SETUP&1) {
        handle_setup();
        done&=~EP0BITS;
    }
    if ((done&IMASK(0)) && ctrl_state==READ_DATA) {
        ctrl_state=STATUS_OUT;
        prime(0,DMA->control,0);
    } else if ((done&OMASK(0)) && ctrl_state==WRITE_LINE) {
        if (DMA->td[0][1]&0x7fff00e8) { stall(); }
        else {
            for (unsigned i=0;i<7;i++) line[i]=DMA->control[i];
            ack();
        }
    } else if (done&EP0BITS) ctrl_state=IDLE;
    if (configured && (done&OMASK(2))) {
        got_request();
        prime(4,DMA->rx,64);
    }
    if (done&IMASK(2)) {
        if (DMA->td[5][1]&0xe8) ++usb_errors;
        tx_busy=0;
    }
}
static void usb_send(const char *p) {
    unsigned n=0;
    while (*p && n<sizeof(DMA->tx)-1) DMA->tx[n++]=*p++;
    if (!(n%64)) DMA->tx[n++]='\r';
    tx_busy=1;
    prime(5,DMA->tx,n);
}
