# iPod touch 1G hardware and driver map

Values are from the iDroid kernel (`arch/arm/mach-apple_iphone`), openiBoot and
the device-tree notes in `qemu-ios/docs/ipod1g`.

SoC: Samsung S5L8900, ARM1176JZF-S (ARMv6), 128 MB RAM at `0x0` (alias `0x08000000`).

| Block | Detail | Kernel driver |
|---|---|---|
| Display | 320x480, controller `0x38900000`, IRQ `0x0D` | `video/iphone-fb.c`, two RGB565 buffers |
| Touch | Zephyr2 on SPI2, chip select GPIO `0x1804`, power `0x701`, reset `0x606`, attention IRQ `0x9b` | `input/touchscreen/zephyr2.c` |
| Buttons | Home GPIO `0x1606`, Sleep `0x1605`; no volume keys | `input/keyboard/iphone_gpio_keys.c` |
| NAND | Raw flash behind Apple's VFL/FTL | `vfl.c`, `ftl.c`, `nand.c`, `block/iphone-block.c` as `nand0` (p1 iPhone OS, p2 media) |
| PMU | PCF50633 on I2C1, IRQ GPIO `0x55` | `mfd/pcf50633*`: battery, charger, RTC, backlight |
| Wi-Fi | Marvell 88W8686 on SDIO, power GPIO `0x1701`, IRQ `0x2A` | `mmc/host/iphone-sdio.c`, `libertas`; firmware is linux-firmware's `sd8686_v8` |
| Audio | WM8758 on I2C1 (8-bit address `0x34`), samples on I2S1; headphone output 1 or 2 unknown | `sound/soc/iphone`, `/dev/eac` in `iphone-eac.c` |
| Accelerometer | LIS331DL on I2C0 | `hwmon/lis331dl.c` |
| Light sensor | ISL29003 on I2C0 | `misc/isl29003.c` |
| USB | Synopsys OTG | `s3c-hsotg` + Android gadget (adb) |

## Differences from the iPhones that iDroid targeted

- PMU and codec sit on I2C **1**, not 0. Selected by `CONFIG_IPODTOUCH_1G`.
- No modem, so openiBoot sends no Wi-Fi MAC/calibration tag. The card's own
  EEPROM must supply the MAC address *(assumed; check on hardware)*.
- The upstream defconfig is for the iPhone 3G and leaves the PMU driver off.

- No microphone, speaker or volume buttons.

## Interrupts

- Two PL192 VICs at `0x38E00000` and `0x38E01000`. Writing zeros to
  `VICINTENABLE` does nothing; use `VICINTENCLEAR`.
- GPIO interrupts are grouped in sevens of 32 at `0x39A00000` and reach the VICs
  as IRQs `0x21`, `0x20`, `0x1f`, 3, 2, 1, 0 for groups 0-6. Buttons: group 1,
  bits 13 and 14. PMU: interrupt `0x55`.

## Risks

- The FTL driver writes to Apple-managed flash. A bug or power loss can corrupt
  the iPhone OS data partition: back up first, and expect a possible restore.
- iPhone OS keeps an offset next to the PMU clock. Setting the time in Android
  may make the iPhone OS clock wrong.
