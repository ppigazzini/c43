// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/**
 * \file hal/keys.c
 * The DMCP key buffer, sleep and delay for the simulator. GTK delivers a key event to btnPressed, btnReleased, btnFnPressed or btnFnReleased. An event
 * GTK dispatches from an iteration of the main loop the calculator code runs, while it is still processing an earlier key, is pushed to the key buffer
 * instead, which is where DMCP leaves a key that arrives during processing.
 */

#include "c47.h"

#define GUI_KEY_BUFFER_SIZE 64

typedef struct {
  int8_t  key;       // 1 to 43 a press, 0 a release
  int8_t  index;     // 0 to 36 for a key, 0 to 5 for a softkey
  bool_t  softkey;
  uint8_t button;    // mouse button, 2 and 3 select the f and g shifts in btnPressed and btnFnPressed
} guiKey_t;

static guiKey_t guiKeys[GUI_KEY_BUFFER_SIZE];
static uint8_t  guiKeysRead       = 0;
static uint8_t  guiKeysWrite      = 0;
static int8_t   lastPushedIndex   = 0;
static bool_t   lastPushedSoftkey = false;
static bool_t   pushedKeyDown     = false;
static guint    dispatchSourceId  = 0;
static gint     scriptDelivery    = 0;
static guint    sysTimerId[4]     = {0, 0, 0, 0};
static char     keyStrings[37][3];
static char     softkeyStrings[6][2];
uint32_t        calc_state        = 0;


// GTK dispatches an event from the main loop at depth gtk_main_level(), or one level deeper while a script delivers its own key. Deeper still, the event
// comes from an iteration the calculator code runs while it is processing.
static bool_t calculatorBusy(void) {
  return g_main_depth() > (gint)gtk_main_level() + scriptDelivery;
}


void keyScriptDeliveryBegin(void) {
  scriptDelivery++;
}


void keyScriptDeliveryEnd(void) {
  scriptDelivery--;
}


// The events GTK has waiting are dispatched before the buffer is tested, so a key reaches the buffer while the calculator code runs, as DMCP's keyboard
// interrupt puts it there. A long computation tests the buffer at every step, and one dispatch each 10 ms keeps that test cheap.
static void dispatchPendingEvents(void) {
  static gint64 lastDispatch = 0;
  const gint64  now          = g_get_monotonic_time();
  if(now - lastDispatch < 10000) {
    return;
  }
  lastDispatch = now;
  while(!ui_is_active && g_main_context_pending(NULL)) {
    g_main_context_iteration(NULL, FALSE);
  }
}


static gboolean setFlag(gpointer flag) {
  *(bool_t *)flag = true;
  return G_SOURCE_REMOVE;
}


// Processes the keys left in the buffer once the calculator is idle, in the order they arrived, as the DMCP main loop does with its buffer.
static gboolean dispatchQueuedKeys(gpointer unusedData) {
  if(calculatorBusy()) {
    return G_SOURCE_CONTINUE;
  }

  while(guiKeysRead != guiKeysWrite) {
    const guiKey_t guiKey = guiKeys[guiKeysRead];
    guiKeysRead = (guiKeysRead + 1) % GUI_KEY_BUFFER_SIZE;

    GdkEvent event;
    memset(&event, 0, sizeof(event));
    event.button.type   = (guiKey.key > 0 ? GDK_BUTTON_PRESS : GDK_BUTTON_RELEASE);
    event.button.button = guiKey.button;

    if(guiKey.softkey) {
      snprintf(softkeyStrings[guiKey.index], sizeof(softkeyStrings[0]), "%c", '1' + guiKey.index);
      if(guiKey.key > 0) {
        btnFnPressed(NULL, &event, softkeyStrings[guiKey.index]);
      }
      else {
        btnFnReleased(NULL, &event, softkeyStrings[guiKey.index]);
      }
    }
    else {
      snprintf(keyStrings[guiKey.index], sizeof(keyStrings[0]), "%02d", guiKey.index);
      if(guiKey.key > 0) {
        btnPressed(NULL, &event, keyStrings[guiKey.index]);
      }
      else {
        btnReleased(NULL, &event, keyStrings[guiKey.index]);
      }
    }
  }

  dispatchSourceId = 0;
  return G_SOURCE_REMOVE;
}


static bool_t pushGuiKey(int key, int index, bool_t softkey, uint8_t button) {
  const uint8_t next = (guiKeysWrite + 1) % GUI_KEY_BUFFER_SIZE;
  if(next == guiKeysRead) {
    return false;
  }
  guiKeys[guiKeysWrite].key     = key;
  guiKeys[guiKeysWrite].index   = index;
  guiKeys[guiKeysWrite].softkey = softkey;
  guiKeys[guiKeysWrite].button  = button;
  guiKeysWrite = next;
  if(key > 0) {
    lastPushedIndex   = index;
    lastPushedSoftkey = softkey;
  }
  if(dispatchSourceId == 0) {
    dispatchSourceId = g_timeout_add(10, dispatchQueuedKeys, NULL);
  }
  return true;
}


bool_t keyQueuedWhileBusy(int key, const GdkEvent *event, const char *data) {
  if(key == 0) {
    pushedKeyDown = false;
  }
  if(!calculatorBusy()) {
    return false;
  }
  if(event->type == GDK_DOUBLE_BUTTON_PRESS || event->type == GDK_TRIPLE_BUTTON_PRESS) {   // GTK repeats the press of a double or triple click
    return true;
  }

  const bool_t softkey = (data[1] == 0);
  const int    index   = softkey ? data[0] - '1' : (data[0] - '0') * 10 + data[1] - '0';
  if(pushGuiKey(key, index, softkey, event->button.button) && key > 0) {
    pushedKeyDown = true;
  }
  return true;
}


int key_empty(void) {
  dispatchPendingEvents();
  return guiKeysRead == guiKeysWrite;
}


int key_push(int k1) {
  if(k1 == 0) {
    return pushGuiKey(0, lastPushedIndex, lastPushedSoftkey, 1);
  }
  if(k1 >= 38) {
    return pushGuiKey(k1, k1 - 38, true, 1);
  }
  return pushGuiKey(k1, k1 - 1, false, 1);
}


int key_tail(void) {
  if(guiKeysRead == guiKeysWrite) {
    return -1;
  }
  return guiKeys[guiKeysRead].key;
}


int key_pop(void) {
  dispatchPendingEvents();
  if(guiKeysRead == guiKeysWrite) {
    return -1;
  }
  const int key = guiKeys[guiKeysRead].key;
  guiKeysRead = (guiKeysRead + 1) % GUI_KEY_BUFFER_SIZE;
  return key;
}


void key_pop_all(void) {
  guiKeysRead = guiKeysWrite;
}


void wait_for_key_release(int tout) {
  bool_t timedOut = false;
  guint  timeoutId = (tout > 0 ? g_timeout_add((guint)tout, setFlag, &timedOut) : 0);
  while(pushedKeyDown && !timedOut) {
    g_main_context_iteration(NULL, TRUE);
  }
  if(timeoutId != 0 && !timedOut) {
    g_source_remove(timeoutId);
  }
}


void sys_sleep(void) {
  g_main_context_iteration(NULL, TRUE);
}


void sys_delay(uint32_t ms_delay) {
  bool_t elapsed = false;
  g_timeout_add(ms_delay, setFlag, &elapsed);
  while(!elapsed) {
    g_main_context_iteration(NULL, TRUE);
  }
}


uint32_t sys_current_ms(void) {
  return (uint32_t)(g_get_monotonic_time() / 1000);
}


static gboolean sysTimerExpired(gpointer timerIx) {
  sysTimerId[GPOINTER_TO_INT(timerIx)] = 0;
  return G_SOURCE_REMOVE;
}


void sys_timer_start(int timer_ix, uint32_t ms_value) {
  if(timer_ix < 0 || timer_ix >= (int)(sizeof(sysTimerId) / sizeof(sysTimerId[0]))) {
    return;
  }
  sys_timer_disable(timer_ix);
  sysTimerId[timer_ix] = g_timeout_add(ms_value, sysTimerExpired, GINT_TO_POINTER(timer_ix));   // its expiry ends the sys_sleep in progress
}


void sys_timer_disable(int timer_ix) {
  if(timer_ix < 0 || timer_ix >= (int)(sizeof(sysTimerId) / sizeof(sysTimerId[0]))) {
    return;
  }
  if(sysTimerId[timer_ix] != 0) {
    g_source_remove(sysTimerId[timer_ix]);
    sysTimerId[timer_ix] = 0;
  }
}
