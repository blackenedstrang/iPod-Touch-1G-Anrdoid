/*
 * Lights module for the iPod touch 1G: the display backlight. The iPod has no
 * other lamps; Android ignores the ones that fail to open.
 *
 * Permission is given by init.ipt1g.rc, which hands the sysfs file to "system".
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <hardware/lights.h>

#define BACKLIGHT "/sys/class/backlight/iphone-bl/"

static int max_brightness(void)
{
	char buf[16] = "";
	int fd = open(BACKLIGHT "max_brightness", O_RDONLY);

	if (fd < 0)
		return -1;
	if (read(fd, buf, sizeof(buf) - 1) < 0)
		buf[0] = 0;
	close(fd);
	return atoi(buf);
}

static int set_backlight(struct light_device_t *dev, const struct light_state_t *state)
{
	unsigned int c = state->color;
	int level = (77 * (c >> 16 & 0xff) + 150 * (c >> 8 & 0xff) + 29 * (c & 0xff)) >> 8;
	int max = max_brightness(), fd, n, err = 0;
	char buf[16];

	(void)dev;
	if (max <= 0)
		return -ENODEV;
	if (level) { /* keep the dimmest setting visible */
		level = level * max / 255;
		if (!level)
			level = 1;
	}
	fd = open(BACKLIGHT "brightness", O_WRONLY);
	if (fd < 0)
		return -errno;
	n = snprintf(buf, sizeof(buf), "%d\n", level);
	if (write(fd, buf, n) != n)
		err = -errno;
	close(fd);
	return err;
}

static int close_light(struct hw_device_t *dev)
{
	free(dev);
	return 0;
}

static int open_light(const struct hw_module_t *module, const char *id, struct hw_device_t **device)
{
	struct light_device_t *dev;

	if (strcmp(id, "backlight"))
		return -EINVAL;
	dev = calloc(1, sizeof(*dev));
	if (!dev)
		return -ENOMEM;
	dev->common.tag = HARDWARE_DEVICE_TAG;
	dev->common.module = (struct hw_module_t *)module;
	dev->common.close = close_light;
	dev->set_light = set_backlight;
	*device = &dev->common;
	return 0;
}

static struct hw_module_methods_t methods = { .open = open_light };

const struct hw_module_t HMI = {
	.tag = HARDWARE_MODULE_TAG,
	.version_major = 1,
	.id = "lights",
	.name = "iPod touch 1G lights",
	.author = "ipt1g",
	.methods = &methods,
};
