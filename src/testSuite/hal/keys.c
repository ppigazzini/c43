// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors


#include "c47.h"

#pragma GCC diagnostic ignored "-Wunused-parameter"

// The headless testSuite has no keyboard: the key buffer stays empty, and a sleep, a delay and a wait for a key release return at once.

uint32_t calc_state = 0;

int key_empty(void) {
  return 1;
}

int key_push(int k1) {
  return 0;
}

int key_tail(void) {
  return -1;
}

int key_pop(void) {
  return -1;
}

void key_pop_all(void) {
}

void wait_for_key_release(int tout) {
}

void sys_sleep(void) {
}

void sys_delay(uint32_t ms_delay) {
}

uint32_t sys_current_ms(void) {
  return (uint32_t)(g_get_monotonic_time() / 1000);
}

void sys_timer_start(int timer_ix, uint32_t ms_value) {
}

void sys_timer_disable(int timer_ix) {
}

bool_t keyQueuedWhileBusy(int key, const GdkEvent *event, const char *data) {
  return false;
}

void keyScriptDeliveryBegin(void) {
}

void keyScriptDeliveryEnd(void) {
}

bool_t keyCalculatorBusy(void) {
  return false;
}

bool_t keyEventBehindWaitingKeys(void) {
  return false;
}

void keyPushKey(const char *data, bool_t press, uint8_t button) {
}

void keyPushClick(const char *data, uint8_t button) {
}

void keyPushPcEvent(const GdkEventKey *event, bool_t press) {
}

void keyDispatchNow(void) {
}
