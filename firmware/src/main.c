#include "board.h"
#include "uart.h"
#include "config.h"
#include "analog.h"
#include "app.h"
#include "modbus.h"
#include "cli.h"

/* LED RUN: nhay 1Hz = co link LAN, nhay nhanh 5Hz = khong co link / W5500 loi.
 * LED ERR: sang = W5500 loi, hoac co kenh AI loi day, hoac mat ket noi Modbus. */
static void led_task(void)
{
    uint32_t t = millis();
    uint32_t period = net_link() ? 1000u : 200u;
    led_run((t % period) < period / 2);
    led_err(!net_ok() || g_ai.fault || app_comm_lost());
}

int main(void)
{
    board_init();                       /* moi ngo ra = 0 ngay tu dau */
    app_init();
    uart_init();
    cfg_load();
    uart_puts("\n\n" FW_NAME "\nGo 'help' de xem lenh.\n");
    analog_init();
    net_init();
    iwdg_start();
    uart_puts("> ");

    for (;;) {
        iwdg_kick();
        analog_task();
        net_task();
        app_task();
        cli_task();
        led_task();
    }
}
