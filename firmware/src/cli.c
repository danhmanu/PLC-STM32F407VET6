/* Dong lenh cau hinh qua cong USB (CH340C / USART1, 115200 8N1). Go "help". */
#include <string.h>
#include "cli.h"
#include "uart.h"
#include "config.h"
#include "analog.h"
#include "app.h"
#include "modbus.h"

static char line[96];
static int  pos;

static const char *ai_name[NUM_AI] = {
    "Do am", "Nhiet do", "N2O", "VAC", "MA4", "SA7", "CO2", "O2", "Ap suat phong", "(du phong)"};

static const char *skip(const char *s) { while (*s == ' ') s++; return s; }
static const char *word_end(const char *s) { while (*s && *s != ' ') s++; return s; }

static bool parse_int(const char **ps, int32_t *out, int base)
{
    const char *s = skip(*ps);
    bool neg = false;
    if (*s == '-') { neg = true; s++; }
    if (base == 16 && s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) s += 2;
    int32_t v = 0;
    int n = 0;
    for (;; s++, n++) {
        int d;
        if (*s >= '0' && *s <= '9') d = *s - '0';
        else if (base == 16 && *s >= 'a' && *s <= 'f') d = *s - 'a' + 10;
        else if (base == 16 && *s >= 'A' && *s <= 'F') d = *s - 'A' + 10;
        else break;
        v = v * base + d;
    }
    if (!n) return false;
    *out = neg ? -v : v;
    *ps = s;
    return true;
}

static bool parse_float(const char **ps, float *out)
{
    const char *s = skip(*ps);
    bool neg = false;
    if (*s == '-') { neg = true; s++; } else if (*s == '+') s++;
    float v = 0;
    int n = 0;
    for (; *s >= '0' && *s <= '9'; s++, n++) v = v * 10.0f + (float)(*s - '0');
    if (*s == '.') {
        float f = 0.1f;
        for (s++; *s >= '0' && *s <= '9'; s++, n++, f *= 0.1f) v += f * (float)(*s - '0');
    }
    if (!n) return false;
    *out = neg ? -v : v;
    *ps = s;
    return true;
}

static bool parse_ip(const char *s, uint8_t ip[4])
{
    for (int i = 0; i < 4; i++) {
        int32_t v;
        if (!parse_int(&s, &v, 10) || v < 0 || v > 255) return false;
        ip[i] = (uint8_t)v;
        if (i < 3) { if (*s != '.') return false; s++; }
    }
    return true;
}

static bool parse_mac(const char *s, uint8_t mac[6])
{
    s = skip(s);
    for (int i = 0; i < 6; i++) {
        int32_t v;
        const char *p = s;
        if (!parse_int(&p, &v, 16) || v < 0 || v > 255 || p - s > 2) return false;
        mac[i] = (uint8_t)v;
        s = p;
        if (i < 5) { if (*s != ':' && *s != '-') return false; s++; }
    }
    return (mac[0] & 1) == 0;                           /* khong cho phep MAC multicast */
}

static void show(void)
{
    uart_puts("\n" FW_NAME " v");
    uart_putu(FW_VERSION >> 8); uart_putc('.'); uart_puthex(FW_VERSION & 0xFF, 2);
    uart_puts("\nIP   "); uart_putip(g_cfg.ip);
    uart_puts("  mask "); uart_putip(g_cfg.mask);
    uart_puts("  gw "); uart_putip(g_cfg.gw);
    uart_puts("\nMAC  ");
    for (int i = 0; i < 6; i++) { if (i) uart_putc(':'); uart_puthex(g_cfg.mac[i], 2); }
    uart_puts("\nW5500 "); uart_puts(net_ok() ? "OK" : "LOI");
    uart_puts(", LAN "); uart_puts(net_link() ? "co link" : "KHONG link");
    uart_puts(", thach anh "); uart_puts(board_hse_ok() ? "HSE" : "HSI (HSE loi!)");
    uart_puts("\nFloat: "); uart_puts(g_cfg.swap_words ? "CDAB (word thap truoc)" : "ABCD (word cao truoc)");
    uart_puts("\nMat ket noi: timeout "); uart_putu(g_cfg.comm_timeout_ms);
    uart_puts(" ms, tat coil mask 0x"); uart_puthex(g_cfg.loss_mask, 8);
    uart_puts(app_comm_lost() ? "  [DANG MAT KET NOI]" : "");
    uart_puts("\nGioi han ON (ms):");
    for (int i = 0; i < NUM_COILS; i++)
        if (g_cfg.max_on_ms[i]) { uart_puts(" c"); uart_putu(i); uart_putc('='); uart_putu(g_cfg.max_on_ms[i]); }
    uart_puts("\n");
}

static void show_ai(void)
{
    uart_puts("Kenh  raw     mA      gia tri   [4mA..20mA]   off   gain  ten\n");
    for (int i = 0; i < NUM_AI; i++) {
        uart_puts("AI"); uart_putu(i + 1); uart_puts(i < 9 ? "   " : "  ");
        uart_putu(g_ai.raw[i]); uart_puts("\t");
        uart_putf(g_ai.ma[i], 2); uart_puts("\t");
        uart_putf(g_ai.value[i], 2); uart_puts("\t[");
        uart_putf(g_cfg.rmin[i], 2); uart_puts(".."); uart_putf(g_cfg.rmax[i], 2); uart_puts("]\t");
        uart_putf(g_cfg.cal_off[i], 3); uart_puts(" "); uart_putf(g_cfg.cal_gain[i], 4); uart_puts("  ");
        uart_puts(ai_name[i]);
        if (g_ai.fault & (1u << i)) uart_puts("  <LOI DAY>");
        uart_puts("\n");
    }
}

static void show_do(void)
{
    uart_puts("Coil: ");
    for (int i = 0; i < NUM_COILS; i++) { uart_putc(app_coil_get(i) ? '1' : '0'); if (i % 4 == 3) uart_putc(' '); }
    uart_puts("\n");
}

static void help(void)
{
    uart_puts(
        "\nLenh:\n"
        "  show                     xem cau hinh\n"
        "  ai                       doc 10 kenh analog\n"
        "  do                       xem trang thai 25 coil\n"
        "  do <coil> <0|1>          bat/tat coil de thu (coil 0..24)\n"
        "  ip <a.b.c.d>             dat IP          mask <a.b.c.d>   gw <a.b.c.d>\n"
        "  mac <xx:xx:xx:xx:xx:xx>  dat MAC\n"
        "  scale <kenh 1-10> <gia tri 4mA> <gia tri 20mA>\n"
        "  cal <kenh 1-10> <offset mA> <gain>     (mA = (mA_do - offset) * gain)\n"
        "  swap <0|1>               thu tu word float: 0 = ABCD, 1 = CDAB\n"
        "  timeout <ms>             mat Modbus -> tat coil trong lossmask (0 = tat tinh nang)\n"
        "  lossmask <hex>           bit n = coil n\n"
        "  maxon <coil> <ms>        thoi gian ON toi da (0 = khong gioi han)\n"
        "  save                     luu flash + ap dung IP\n"
        "  defaults                 tra ve mac dinh (chua luu)\n"
        "  reboot\n");
}

static void ok(void) { uart_puts("OK (go 'save' de luu)\n"); }
static void bad(void) { uart_puts("Sai tham so. Go 'help'.\n"); }

static void exec(char *s)
{
    s = (char *)skip(s);
    const char *arg = skip(word_end(s));
    size_t n = (size_t)(word_end(s) - s);
#define IS(w) (n == sizeof(w) - 1 && !strncmp(s, w, n))
    int32_t a, b;
    float f1, f2;

    if (n == 0) return;
    if (IS("help") || IS("?")) help();
    else if (IS("show")) show();
    else if (IS("ai")) show_ai();
    else if (IS("do")) {
        if (!*arg) show_do();
        else if (parse_int(&arg, &a, 10) && parse_int(&arg, &b, 10) && a >= 0 && a < NUM_COILS) {
            app_coil_set(a, b != 0);
            show_do();
        } else bad();
    }
    else if (IS("ip"))   { if (parse_ip(arg, g_cfg.ip)) ok(); else bad(); }
    else if (IS("mask")) { if (parse_ip(arg, g_cfg.mask)) ok(); else bad(); }
    else if (IS("gw"))   { if (parse_ip(arg, g_cfg.gw)) ok(); else bad(); }
    else if (IS("mac"))  { if (parse_mac(arg, g_cfg.mac)) ok(); else bad(); }
    else if (IS("scale")) {
        if (parse_int(&arg, &a, 10) && a >= 1 && a <= NUM_AI && parse_float(&arg, &f1) &&
            parse_float(&arg, &f2) && f1 != f2) {
            g_cfg.rmin[a - 1] = f1; g_cfg.rmax[a - 1] = f2; ok();
        } else bad();
    }
    else if (IS("cal")) {
        if (parse_int(&arg, &a, 10) && a >= 1 && a <= NUM_AI && parse_float(&arg, &f1) &&
            parse_float(&arg, &f2) && f2 > 0.5f && f2 < 2.0f) {
            g_cfg.cal_off[a - 1] = f1; g_cfg.cal_gain[a - 1] = f2; ok();
        } else bad();
    }
    else if (IS("swap")) {
        if (parse_int(&arg, &a, 10) && (a == 0 || a == 1)) { g_cfg.swap_words = (uint8_t)a; ok(); } else bad();
    }
    else if (IS("timeout")) {
        if (parse_int(&arg, &a, 10) && a >= 0) { g_cfg.comm_timeout_ms = (uint32_t)a; ok(); } else bad();
    }
    else if (IS("lossmask")) {
        if (parse_int(&arg, &a, 16)) { g_cfg.loss_mask = (uint32_t)a & ((1u << NUM_COILS) - 1u); ok(); } else bad();
    }
    else if (IS("maxon")) {
        if (parse_int(&arg, &a, 10) && a >= 0 && a < NUM_COILS && parse_int(&arg, &b, 10) && b >= 0) {
            g_cfg.max_on_ms[a] = (uint32_t)b; ok();
        } else bad();
    }
    else if (IS("save")) {
        uart_puts("Dang ghi flash...\n");
        if (cfg_save() == 0) { uart_puts("Da luu.\n"); net_reconfigure(); }
        else uart_puts("LOI ghi flash!\n");
    }
    else if (IS("defaults")) { cfg_defaults(); ok(); }
    else if (IS("reboot")) { uart_puts("Khoi dong lai...\n"); delay_ms(20); system_reset(); }
    else uart_puts("Khong hieu lenh. Go 'help'.\n");
#undef IS
}

void cli_task(void)
{
    int c;
    while ((c = uart_getc()) >= 0) {
        if (c == '\r' || c == '\n') {
            if (pos == 0 && c == '\n') continue;        /* bo qua \n sau \r */
            uart_puts("\n");
            line[pos] = 0;
            exec(line);
            pos = 0;
            uart_puts("> ");
        } else if (c == 8 || c == 127) {
            if (pos) { pos--; uart_puts("\b \b"); }
        } else if (c >= 32 && c < 127 && pos < (int)sizeof line - 1) {
            line[pos++] = (char)c;
            uart_putc((char)c);
        }
    }
}
