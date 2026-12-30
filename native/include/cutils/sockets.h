/* What wpa_supplicant uses of Android's libcutils, which the NDK leaves out. */
#pragma once
#include <stdio.h>
#include <stdlib.h>

/* init passes the sockets named in a service's section through the environment. */
static inline int android_get_control_socket(const char *name)
{
	char key[64];
	const char *fd;

	snprintf(key, sizeof(key), "ANDROID_SOCKET_%s", name);
	fd = getenv(key);
	return fd ? atoi(fd) : -1;
}
