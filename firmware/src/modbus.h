#ifndef MODBUS_H
#define MODBUS_H
#include <stdint.h>
#include <stdbool.h>

#define MB_PORT     502
#define MB_SOCKETS  4                   /* toi da 4 client (HMI/SCADA) dong thoi */

/* Xu ly 1 PDU Modbus. Tra ve do dai PDU tra loi. */
uint16_t mb_pdu(const uint8_t *req, uint16_t len, uint8_t *resp);

void net_init(void);
void net_task(void);
bool net_ok(void);
bool net_link(void);
void net_reconfigure(void);             /* ap dung lai IP/MAC sau khi doi cau hinh */

#endif
