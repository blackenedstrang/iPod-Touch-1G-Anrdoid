/* Host test for the tap/hold state machine added by kernel patch 0003.
 * gcc -Wall -Werror -Iwork/kernel/drivers/input/keyboard tests/test_key_gesture.c && ./a.out */
#include <assert.h>
#include <stdio.h>
#include "iphone_key_gesture.h"

int main(void)
{
	struct key_gesture g = { KEY_GESTURE_IDLE };

	/* tap */
	assert(key_gesture_edge(&g, 1) == KEY_GESTURE_ARM);
	assert(key_gesture_edge(&g, 1) == 0);	/* bounce / resample */
	assert(key_gesture_edge(&g, 0) == (KEY_GESTURE_DISARM | KEY_GESTURE_TAP));
	/* timer lost the race with the release: nothing happens */
	assert(key_gesture_timeout(&g) == 0);
	assert(key_gesture_edge(&g, 0) == 0);

	/* hold */
	assert(key_gesture_edge(&g, 1) == KEY_GESTURE_ARM);
	assert(key_gesture_timeout(&g) == KEY_GESTURE_HOLD_DOWN);
	assert(key_gesture_timeout(&g) == 0);
	assert(key_gesture_edge(&g, 1) == 0);
	assert(key_gesture_edge(&g, 0) == KEY_GESTURE_HOLD_UP);
	assert(g.state == KEY_GESTURE_IDLE);

	puts("key_gesture: ok");
	return 0;
}
