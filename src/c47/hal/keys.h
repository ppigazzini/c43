// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/**
 * \file hal/keys.h
 * Key buffer, sleep, delay and the calc_state bits.
 * DMCP functions should follow specification at
 * https://technical.swissmicros.com/dmcp/doc/DMCP-ifc-html/
 */
#if !defined(KEYS_H)
  #define KEYS_H

#if !defined(DMCP_BUILD)
  // the calc_state bits the shared code sets and tests, at their DMCP positions
  #define STAT_RUNNING       0x00000002u
  #define STAT_SUSPENDED     0x00000004u
  #define STAT_KEYUP_WAIT    0x00000008u
  #define STAT_PGM_END       0x00000200u
  #define STAT_CLK_WKUP_FLAG 0x00001000u

  extern uint32_t calc_state;
  #define ST(x)     ((x) & calc_state)
  #define SET_ST(x) (calc_state |= (x))
  #define CLR_ST(x) (calc_state &= ~(x))

  // mimic DMCP functions
  /**
   * Key buffer. A press is pushed as its key code, 1 to 37 for the keys and 38 to 43 for the softkeys, and a release as 0.
   * key_pop and key_tail return -1 when the buffer is empty, key_tail without taking the key.
   */
  int      key_empty           (void);
  int      key_push            (int k1);
  int      key_tail            (void);
  int      key_pop             (void);
  void     key_pop_all         (void);

  /**
   * Returns when no pushed key is down, or after tout ms when tout is above 0.
   */
  void     wait_for_key_release(int tout);

  /**
   * Returns after the next event: a key, a timer or a GUI event.
   */
  void     sys_sleep           (void);
  void     sys_delay           (uint32_t ms_delay);
  uint32_t sys_current_ms      (void);
  void     sys_timer_start     (int timer_ix, uint32_t ms_value);
  void     sys_timer_disable   (int timer_ix);

  /**
   * The simulator pushes the C47 key numbers themselves, so there is no physical layout to convert.
   */
  static inline int convertKeyCode(int key) {
    return key;
  }

  /**
   * Pushes a key event to the key buffer when it arrives while the calculator is still processing an earlier one, which is when DMCP leaves a key in its
   * buffer. The code that waits for a key pops it there, and a key still in the buffer is processed once the calculator is idle again.
   *
   * \param[in] key   key code of a press, 0 for a release
   * \param[in] event the GTK event of the press or release
   * \param[in] data  the key string of btnPressed or btnFnPressed
   * \return true when the event is pushed, so the caller does not process it now
   */
  bool_t   keyQueuedWhileBusy  (int key, const GdkEvent *event, const char *data);

  /**
   * Marks the GTK iteration a script runs before gtk_main() to deliver its own key event. The calculator is idle for that event, and an event GTK
   * dispatches from inside its processing counts as arriving while the calculator is busy.
   */
  void     keyScriptDeliveryBegin(void);
  void     keyScriptDeliveryEnd  (void);

  /**
   * True while the calculator is processing: a key event that arrives now goes to the key buffer.
   */
  bool_t   keyCalculatorBusy        (void);

  /**
   * True while keys still wait in the buffer for the calculator to be idle: an event that arrives now goes behind them.
   */
  bool_t   keyEventBehindWaitingKeys(void);

  /**
   * Pushes a press or a release of a calculator key.
   *
   * \param[in] data   the key string of btnPressed, "00" to "36", or of btnFnPressed, "1" to "6"
   * \param[in] press  true for a press, false for a release
   * \param[in] button mouse button: 1 plain, 2 with the f shift, 3 with the g shift
   */
  void     keyPushKey               (const char *data, bool_t press, uint8_t button);

  /**
   * Pushes a press and a release of a calculator key, as a click gives them.
   */
  void     keyPushClick             (const char *data, uint8_t button);

  /**
   * Pushes a PC keyboard event, which has no key code: keyPressed or keyReleased takes it once the calculator is idle.
   */
  void     keyPushPcEvent           (const GdkEventKey *event, bool_t press);

  /**
   * Processes the keys in the buffer now, unless the calculator is busy.
   */
  void     keyDispatchNow           (void);
#endif // !DMCP_BUILD
#endif // !KEYS_H
