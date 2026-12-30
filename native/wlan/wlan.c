/*
 * Android 2.2 turns Wi-Fi on by loading /system/lib/modules/wlan.ko and checks
 * /proc/modules for the name. The iPod's driver (libertas) is built into the
 * kernel, so this module only has to exist.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License version 2 as
 * published by the Free Software Foundation.
 */
#include <linux/init.h>
#include <linux/module.h>

static int __init wlan_init(void)
{
	return 0;
}

static void __exit wlan_exit(void)
{
}

module_init(wlan_init);
module_exit(wlan_exit);
MODULE_LICENSE("GPL");
