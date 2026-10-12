// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/**
 * \file hal/keys.c
 * The DMCP key buffer, sleep and delay for the simulator. GTK delivers a key event to btnPressed, btnReleased, btnFnPressed or btnFnReleased, and a PC
 * keyboard event to keyPressed or keyReleased. An event GTK dispatches from an iteration of the main loop the calculator code runs, while it is still
 * processing an earlier key, is pushed to the key buffer instead, which is where DMCP leaves a key that arrives during processing.
 */

#include "c47.h"
#include "c47-gtk.h"

#define GUI_KEY_BUFFER_SIZE 64

typedef struct {
  int8_t  key;       // 1 to 43 a press, 0 a release, -1 a PC keyboard event, which has no key code
  int8_t  index;     // 0 to 36 for a key, 0 to 5 for a softkey
  bool_t  softkey;
  uint8_t button;    // mouse button, 2 and 3 select the f and g shifts in btnPressed and btnFnPressed
  bool_t  press;     // a PC keyboard event: a press or a release of keyval, with the modifier state
  guint   keyval;
  guint   state;
} guiKey_t;

static guiKey_t guiKeys[GUI_KEY_BUFFER_SIZE];
static uint8_t  guiKeyCount       = 0;
static int8_t   lastPushedIndex   = 0;
static bool_t   lastPushedSoftkey = false;
static bool_t   pushedKeyDown     = false;
static guint    dispatchSourceId  = 0;
static gint     dispatchingDepth  = -1;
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


bool_t keyCalculatorBusy(void) {
  return calculatorBusy();
}


// An event that arrives while keys still wait in the buffer goes behind them, so that the keys are processed in the order they arrived. The key the
// dispatch hands over is not one of these: it comes at the depth the dispatch runs at.
bool_t keyEventBehindWaitingKeys(void) {
  return guiKeyCount > 0 && g_main_depth() != dispatchingDepth;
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


static void removeGuiKey(uint8_t position) {
  memmove(&guiKeys[position], &guiKeys[position + 1], (guiKeyCount - position - 1) * sizeof(guiKey_t));
  guiKeyCount--;
}


// The first entry with a key code, a press or a release: the part of the buffer DMCP has. A PC keyboard event stays for the dispatch.
static int firstKeyCode(void) {
  for(int i = 0; i < guiKeyCount; i++) {
    if(guiKeys[i].key >= 0) {
      return i;
    }
  }
  return -1;
}


static void dispatchGuiKey(const guiKey_t *guiKey) {
  if(guiKey->key < 0) {
    GdkEventKey keyEvent;
    memset(&keyEvent, 0, sizeof(keyEvent));
    keyEvent.type   = (guiKey->press ? GDK_KEY_PRESS : GDK_KEY_RELEASE);
    keyEvent.keyval = guiKey->keyval;
    keyEvent.state  = guiKey->state;
    if(guiKey->press) {
      keyPressed(NULL, &keyEvent, NULL);
    }
    else {
      keyReleased(NULL, &keyEvent, NULL);
    }
    return;
  }

  GdkEvent event;
  memset(&event, 0, sizeof(event));
  event.button.type   = (guiKey->key > 0 ? GDK_BUTTON_PRESS : GDK_BUTTON_RELEASE);
  event.button.button = guiKey->button;

  if(guiKey->softkey) {
    snprintf(softkeyStrings[guiKey->index], sizeof(softkeyStrings[0]), "%c", '1' + guiKey->index);
    if(guiKey->key > 0) {
      btnFnPressed(NULL, &event, softkeyStrings[guiKey->index]);
    }
    else {
      btnFnReleased(NULL, &event, softkeyStrings[guiKey->index]);
    }
  }
  else {
    snprintf(keyStrings[guiKey->index], sizeof(keyStrings[0]), "%02d", guiKey->index);
    if(guiKey->key > 0) {
      btnPressed(NULL, &event, keyStrings[guiKey->index]);
    }
    else {
      btnReleased(NULL, &event, keyStrings[guiKey->index]);
    }
  }
}


// Processes the buffer in the order the keys arrived, as the DMCP main loop does with its buffer.
static void drainGuiKeys(void) {
  const gint outerDepth = dispatchingDepth;
  dispatchingDepth = g_main_depth();
  while(guiKeyCount > 0) {
    const guiKey_t guiKey = guiKeys[0];
    removeGuiKey(0);
    dispatchGuiKey(&guiKey);
  }
  dispatchingDepth = outerDepth;
}


// Processes the keys left in the buffer once the calculator is idle.
static gboolean dispatchQueuedKeys(gpointer unusedData) {
  if(calculatorBusy()) {
    return G_SOURCE_CONTINUE;
  }
  drainGuiKeys();
  dispatchSourceId = 0;
  return G_SOURCE_REMOVE;
}


void keyDispatchNow(void) {
  if(calculatorBusy()) {
    return;
  }
  if(dispatchSourceId != 0) {
    g_source_remove(dispatchSourceId);
    dispatchSourceId = 0;
  }
  drainGuiKeys();
}


static bool_t pushEntry(const guiKey_t *guiKey) {
  if(guiKeyCount == GUI_KEY_BUFFER_SIZE) {
    return false;
  }
  guiKeys[guiKeyCount++] = *guiKey;
  if(dispatchSourceId == 0) {
    dispatchSourceId = g_timeout_add(10, dispatchQueuedKeys, NULL);
  }
  return true;
}


static bool_t pushGuiKey(int key, int index, bool_t softkey, uint8_t button) {
  guiKey_t guiKey;
  memset(&guiKey, 0, sizeof(guiKey));
  guiKey.key     = key;
  guiKey.index   = index;
  guiKey.softkey = softkey;
  guiKey.button  = button;
  if(!pushEntry(&guiKey)) {
    return false;
  }
  if(key > 0) {
    lastPushedIndex   = index;
    lastPushedSoftkey = softkey;
  }
  return true;
}


// "00" to "36" is a key and "1" to "6" a softkey, the strings btnPressed and btnFnPressed take
static int keyIndex(const char *data, bool_t *softkey) {
  *softkey = (data[1] == 0);
  return *softkey ? data[0] - '1' : (data[0] - '0') * 10 + data[1] - '0';
}


bool_t keyQueuedWhileBusy(int key, const GdkEvent *event, const char *data) {
  if(key == 0) {
    pushedKeyDown = false;
  }
  if(!calculatorBusy() && !keyEventBehindWaitingKeys()) {
    return false;
  }
  if(event->type == GDK_DOUBLE_BUTTON_PRESS || event->type == GDK_TRIPLE_BUTTON_PRESS) {   // GTK repeats the press of a double or triple click
    return true;
  }

  bool_t    softkey;
  const int index = keyIndex(data, &softkey);
  if(pushGuiKey(key, index, softkey, event->button.button) && key > 0) {
    pushedKeyDown = true;
  }
  return true;
}


void keyPushKey(const char *data, bool_t press, uint8_t button) {
  bool_t    softkey;
  const int index = keyIndex(data, &softkey);
  if(pushGuiKey(press ? (softkey ? index + 38 : index + 1) : 0, index, softkey, button)) {
    pushedKeyDown = press;
  }
}


void keyPushClick(const char *data, uint8_t button) {
  keyPushKey(data, true, button);
  keyPushKey(data, false, button);
}


void keyPushPcEvent(const GdkEventKey *event, bool_t press) {
  guiKey_t guiKey;
  memset(&guiKey, 0, sizeof(guiKey));
  guiKey.key    = -1;
  guiKey.press  = press;
  guiKey.keyval = event->keyval;
  guiKey.state  = event->state;
  pushEntry(&guiKey);
}


int key_empty(void) {
  dispatchPendingEvents();
  return firstKeyCode() < 0;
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
  const int position = firstKeyCode();
  return position < 0 ? -1 : guiKeys[position].key;
}


int key_pop(void) {
  dispatchPendingEvents();
  const int position = firstKeyCode();
  if(position < 0) {
    return -1;
  }
  const int key = guiKeys[position].key;
  removeGuiKey(position);
  return key;
}


void key_pop_all(void) {
  uint8_t kept = 0;
  for(uint8_t i = 0; i < guiKeyCount; i++) {
    if(guiKeys[i].key < 0) {
      guiKeys[kept++] = guiKeys[i];
    }
  }
  guiKeyCount = kept;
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
