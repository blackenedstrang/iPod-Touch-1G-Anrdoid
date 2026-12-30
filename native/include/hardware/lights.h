/*
 * The parts of Android 2.2's hardware/hardware.h and hardware/lights.h that a
 * lights module needs. The layouts are Android's binary interface.
 *
 * Copyright (C) 2008 The Android Open Source Project
 * Licensed under the Apache License, Version 2.0;
 * http://www.apache.org/licenses/LICENSE-2.0
 */
#pragma once
#include <stdint.h>

#define TAG4(a, b, c, d) (((a) << 24) | ((b) << 16) | ((c) << 8) | (d))
#define HARDWARE_MODULE_TAG TAG4('H', 'W', 'M', 'T')
#define HARDWARE_DEVICE_TAG TAG4('H', 'W', 'D', 'T')

struct hw_module_t;
struct hw_device_t;

struct hw_module_methods_t {
	int (*open)(const struct hw_module_t *module, const char *id, struct hw_device_t **device);
};

struct hw_module_t {
	uint32_t tag;
	uint16_t version_major;
	uint16_t version_minor;
	const char *id;
	const char *name;
	const char *author;
	struct hw_module_methods_t *methods;
	void *dso;
	uint32_t reserved[32 - 7];
};

struct hw_device_t {
	uint32_t tag;
	uint32_t version;
	struct hw_module_t *module;
	uint32_t reserved[12];
	int (*close)(struct hw_device_t *device);
};

struct light_state_t {
	unsigned int color;	/* 0xffRRGGBB */
	int flashMode;
	int flashOnMS;
	int flashOffMS;
	int brightnessMode;
};

struct light_device_t {
	struct hw_device_t common;
	int (*set_light)(struct light_device_t *dev, const struct light_state_t *state);
};
