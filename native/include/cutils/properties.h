/* What wpa_supplicant uses of Android's libcutils, which the NDK leaves out. */
#pragma once
#include <string.h>
#include <sys/system_properties.h>
#define PROPERTY_VALUE_MAX PROP_VALUE_MAX

static inline int property_get(const char *key, char *value, const char *def)
{
	int len = __system_property_get(key, value);

	if (len <= 0 && def) {
		strcpy(value, def);
		len = strlen(value);
	}
	return len;
}
