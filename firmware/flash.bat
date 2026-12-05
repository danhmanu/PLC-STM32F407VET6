@echo off
REM Nap firmware qua USB-C (CH340C) bang stm32flash. Cach dung: flash.bat COM5
REM Can cam jumper AUTO-BOOT (JP301). Neu khong co jumper: giu BOOT, bam RESET, nha BOOT roi chay lenh.
set PORT=%1
if "%PORT%"=="" set PORT=COM5
stm32flash -b 115200 -i "rts&-dtr,-rts&dtr,-dtr:rts&-dtr,-rts" -w build\plc_fw.bin -v -g 0x08000000 %PORT%
