// SPDX-License-Identifier: GPL-2.0-or-later

#include QMK_KEYBOARD_H
#include <math.h>
#include <string.h>
#ifdef SPLIT_KEYBOARD
#    include "transactions.h"  // skipped by `qmk c2json`: its plain preprocessor cannot find this header
#endif

enum layers {
    _BASE,
    _DEV,
    _TMUX,
    _ALT,
    _NAV,
    _NUMPAD,
    _SYM,
    _MOUSE,
};

/*
 * Macros (previously Vial EEPROM macros 0-15):
 *   MACRO_0 = Ctrl+Alt+Shift+X
 *   MACRO_2 = Ctrl+Alt+Shift+Z
 */
enum custom_keycodes {
    MACRO_0 = SAFE_RANGE,
    MACRO_2,

    /* DEV (nvim) layer, <leader> = space; keys sit on their mnemonic letter. Search group */
    NV_SF, NV_SG, NV_SW, NV_RR, NV_SB, NV_SRES,
    /* nvim, file / format */
    NV_EX, NV_WQ, NV_W, NV_QB, NV_FMT,
    /* nvim, LSP */
    NV_GRN, NV_GRD, NV_GRR, NV_GRA,
    /* vim text objects: ci( ci" ci{ vi( vi{ */
    NV_CIP, NV_CIQ, NV_CIB, NV_VIP, NV_VIB,
    /* nvim mini.surround: add around word / delete / replace */
    NV_SADD, NV_SDEL, NV_SREP,

    /* TMUX layer (prefix C-b), custom binds from .tmux.conf */
    TM_Y, TM_S, TM_D, TM_R,
    /* tmux, windows / panes */
    TM_NEW, TM_KILL, TM_VSPL, TM_HSPL, TM_ZOOM, TM_COPY, TM_NEXT, TM_PREV,
    /* tmux, pane focus */
    TM_PL, TM_PD, TM_PU, TM_PR, TM_PNXT,
    /* tmux, window list / jump / rename */
    TM_LIST, TM_W1, TM_W2, TM_W3, TM_W4, TM_W5, TM_REN,
};

#define DEV_FIRST NV_SF
#define DEV_LAST  TM_REN

/*
 * Base layer. Where a key has two lines, the top is the tap and the bottom is the hold.
 * "Alt L" is the Alt shortcut layer; plain Alt is on B (left Alt) and N (right Alt).
 * "once" = tap for the next key only, or hold.
 *
 *  ┌──────┬──────┬──────┬──────┬──────┐                                ┌──────┬──────┬──────┬──────┬──────┐
 *  │  1   │  2   │  3   │  4   │  5   ├──────┐                  ┌──────┤  6   │  7   │  8   │  9   │  0   │
 *  ├──────┼──────┼──────┼──────┼──────┤ PgUp │                  │  -   ├──────┼──────┼──────┼──────┼──────┤
 *  │  Q   │  W   │  E   │  R   │  T   ├──────┤                  ├──────┤  Y   │  U   │  I   │  O   │  P   │
 *  ├──────┼──────┼──────┼──────┼──────┤ PgDn │                  │  =   ├──────┼──────┼──────┼──────┼──────┤
 *  │  A   │  S   │  D   │  F   │  G   ├──────┘                  └──────┤  H   │  J   │  K   │  L   │  ;   │
 *  │ Ctrl │      │      │ Ctrl │ Shift│                                │ Shift│ Ctrl │      │      │ GUI  │
 *  ├──────┼──────┼──────┼──────┼──────┤                                ├──────┼──────┼──────┼──────┼──────┤
 *  │  Z   │  X   │  C   │  V   │  B   │                                │  N   │  M   │  ,   │  .   │  /   │
 *  │      │      │      │Numpad│ L Alt│                                │ R Alt│      │      │      │      │
 *  └──────┴──────┴──────┴──────┴──────┘                                └──────┴──────┴──────┴──────┴──────┘
 *                         ┌──────┬──────┬──────┐      ┌──────┬──────┬──────┐
 *                         │ Esc  │ Tmux │ Dev  │      │ Home │ End  │  '   │
 *                         │ Nav  │ once │ once │      │      │      │ Nav  │
 *                         ├──────┼──────┼──────┤      ├──────┼──────┼──────┤
 *                         │ Bspc │ Tab  │ Del  │      │  \   │ Ent  │ Spc  │
 *                         │      │ Alt L│      │      │Numpad│ Nav  │      │
 *                         └──────┴──────┴──────┘      └──────┴──────┴──────┘
 *
 * Layer lock: while Nav is held, tap / to keep it on; while Numpad is held, tap B.
 * The same key unlocks it again.
 */

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [_BASE] = LAYOUT(
        // left                          right
        KC_1,    KC_2,    KC_3,    KC_4,    KC_5,  KC_PGUP, 	KC_MINS,  KC_6,    KC_7,    KC_8,    KC_9,    KC_0,  
        KC_Q,    KC_W,    KC_E,    KC_R,    KC_T,  KC_PGDN,    	KC_EQL, KC_Y,    KC_U,    KC_I,    KC_O,    KC_P,   
        LCTL_T(KC_A), KC_S, KC_D, LCTL_T(KC_F), LSFT_T(KC_G),       LSFT_T(KC_H), LCTL_T(KC_J), KC_K, KC_L, RGUI_T(KC_SCLN),
        KC_Z,    KC_X,    KC_C,    LT(_NUMPAD, KC_V), LALT_T(KC_B),       RALT_T(KC_N), KC_M, KC_COMM, KC_DOT, KC_SLSH,
        // left thumbs                   right thumbs
        LT(_NAV, KC_ESC), OSL(_TMUX), OSL(_DEV),                    KC_HOME,   KC_END,  LT(_NAV, KC_QUOT),
        KC_BSPC, LT(_ALT, KC_TAB), KC_DEL,                         LT(_NUMPAD, KC_BSLS), LT(_NAV, KC_ENT), KC_SPC
    ),

    /* nvim macros, tap (one-shot, next key only) or hold left thumb, top row 3rd key. Each macro sits on its mnemonic letter. */
    [_DEV] = LAYOUT(
        _______, _______, _______, _______, NV_WQ,   _______,       _______, _______, _______, _______, _______, _______,
        NV_QB,   NV_SW,   NV_EX,   NV_RR,   NV_FMT,  _______,       _______, NV_VIB,  NV_VIP,  NV_CIP,  NV_CIQ,  NV_CIB,
        NV_SADD, NV_SRES, NV_GRD,  NV_SF,   NV_SG,                  _______, _______, _______, _______, _______,
        NV_W,    NV_SDEL, NV_SREP, _______, NV_SB,                  NV_GRN,  NV_GRR,  NV_GRA,  _______, _______,
        _______, _______, _______,                                   _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______
    ),

    /* tmux macros (C-b prefix), tap (one-shot, next key only) or hold left thumb, top row 2nd key. Letters match the tmux key where possible */
    [_TMUX] = LAYOUT(
        TM_W1,   TM_W2,   TM_W3,   TM_W4,   TM_W5,   TM_VSPL,       TM_HSPL, _______, _______, _______, _______, _______,
        _______, TM_LIST, _______, TM_R,    _______, _______,       _______, TM_Y,    _______, _______, TM_PNXT, TM_PREV,
        _______, TM_S,    TM_D,    _______, _______,                TM_PL,   TM_PD,   TM_PU,   TM_PR,   _______,
        TM_ZOOM, TM_KILL, TM_NEW,  _______, _______,                TM_NEXT, _______, TM_REN,  _______, TM_COPY,
        _______, _______, _______,                                   _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______
    ),

    /* alt shortcuts, hold left thumb Tab. Inner column (PgUp / PgDn keys) = Meh+X / Meh+Z. */
    [_ALT] = LAYOUT(
        LALT(KC_1), LALT(KC_2), LALT(KC_3), LALT(KC_4), LALT(KC_5), MACRO_0,    _______, _______, _______, _______, _______, _______,
        LALT(KC_Q), _______, _______, _______, _______, MACRO_2,                _______, _______, _______, _______, _______, _______,
        LSFT(LALT(KC_1)), LSFT(LALT(KC_2)), LSFT(LALT(KC_3)), LSFT(LALT(KC_4)), LSFT(LALT(KC_5)),    _______, _______, _______, LALT(KC_SCLN), _______,
        LALT(KC_Z), LALT(KC_X), LALT(KC_C), LALT(KC_V), LALT(KC_B),             _______, _______, _______, _______, _______,
        _______, _______, _______,                                              LALT(KC_UP), LALT(KC_RGHT), _______,
        _______, _______, _______,                                              LALT(KC_DOWN), _______, LALT(KC_LEFT)
    ),

    /*
     * navigation / F-keys / game keys. Hold Esc, Enter or the ' thumb key; while held, tap / to lock
     * it on (tap / again to unlock).
     *
     * The left hand is the game side. Every key there is a plain key (no tap-hold), so it reacts at once
     * and can be held:
     *   S D F G  = A S W D: left, back, forward, right, the h j k l order
     *   E R T    = Q E R
     *   Bspc     = Space
     *   around   = Tab, F, Shift, Ctrl, X C V B, M and Alt
     */
    [_NAV] = LAYOUT(
        KC_F1,   KC_F2,   KC_F3,   KC_F4,   KC_F5,   _______,       _______, KC_F6,   KC_F7,   KC_F8,   KC_F9,   KC_F10,
        KC_TAB,  KC_F,    KC_Q,    KC_E,    KC_R,    _______,       _______, _______, _______, _______, _______, KC_F11,
        KC_LSFT, KC_A,    KC_S,    KC_W,    KC_D,                   KC_LEFT, KC_DOWN, KC_UP,   KC_RGHT, KC_F12,
        KC_LCTL, KC_X,    KC_C,    KC_V,    KC_B,                   _______, _______, _______, _______, QK_LLCK,
        _______, KC_M,    KC_HOME,                                   KC_VOLU, KC_VOLD, _______,
        KC_SPC,  KC_LALT, _______,                                   _______, _______, _______
    ),

    /* numpad, hold V or the \ thumb key; while held, tap B to lock it on (tap B again to unlock). Left hand = RGB controls. */
    [_NUMPAD] = LAYOUT(
        _______, _______, _______, _______, _______, _______,       _______, KC_PAST, KC_PSLS, KC_PMNS, _______, _______,
        RM_TOGG, RM_NEXT, RM_PREV, RM_HUEU, RM_HUED, RM_SATU,       _______, KC_P7,   KC_P8,   KC_P9,   KC_PPLS, _______,
        RM_SATD, RM_VALU, RM_VALD, RM_SPDU, RM_SPDD,                KC_P4,   KC_P5,   KC_P6,   _______, _______,
        RGB_M_P, RGB_M_B, RGB_M_R, _______, QK_LLCK,                KC_P1,   KC_P2,   KC_P3,   KC_PDOT, _______,
        _______, _______, _______,                                   _______, _______, KC_P0,
        _______, _______, _______,                                   _______, KC_PDOT, KC_P0
    ),

    [_SYM] = LAYOUT(
        _______, _______, _______, _______, _______, _______,       _______, _______, _______, _______, _______, _______,
        _______, _______, _______, _______, _______, _______,       _______, _______, _______, _______, _______, _______,
        _______, _______, _______, _______, _______,                _______, _______, _______, _______, _______,
        _______, _______, _______, _______, _______,                _______, _______, _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______
    ),

    /* mouse keys; no key on the base layer switches to this layer yet */
    [_MOUSE] = LAYOUT(
        _______, _______, _______, _______, _______, _______,       _______, _______, _______, _______, _______, _______,
        _______, _______, _______, _______, _______, _______,       _______, _______, MS_BTN1, MS_UP,   MS_BTN2, _______,
        _______, _______, _______, _______, _______,                _______, MS_LEFT, MS_DOWN, MS_RGHT, _______,
        _______, _______, _______, _______, _______,                _______, _______, _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______,
        _______, _______, _______,                                   _______, _______, _______
    ),
};

enum combo_events {
    CB_UI_LPRN,
    CB_IO_RPRN,
    CB_JK_LBRC,
    CB_KL_RBRC,
    CB_MCOMM_LCBR,
    CB_COMMDOT_RCBR,
    CB_45_PSCR,
    CB_ER_GRV,
    CB_RT_TILD,
    CB_YU_SLSH,
};

const uint16_t PROGMEM cb_ui[]      = {KC_U, KC_I, COMBO_END};
const uint16_t PROGMEM cb_io[]      = {KC_I, KC_O, COMBO_END};
const uint16_t PROGMEM cb_jk[]      = {LCTL_T(KC_J), KC_K, COMBO_END};
const uint16_t PROGMEM cb_kl[]      = {KC_K, KC_L, COMBO_END};
const uint16_t PROGMEM cb_mcomm[]   = {KC_M, KC_COMM, COMBO_END};
const uint16_t PROGMEM cb_commdot[] = {KC_COMM, KC_DOT, COMBO_END};
const uint16_t PROGMEM cb_45[]      = {KC_4, KC_5, COMBO_END};
const uint16_t PROGMEM cb_er[]      = {KC_E, KC_R, COMBO_END};
const uint16_t PROGMEM cb_rt[]      = {KC_R, KC_T, COMBO_END};
const uint16_t PROGMEM cb_yu[]      = {KC_Y, KC_U, COMBO_END};

combo_t key_combos[] = {
    [CB_UI_LPRN]      = COMBO(cb_ui, KC_LPRN),
    [CB_IO_RPRN]      = COMBO(cb_io, KC_RPRN),
    [CB_JK_LBRC]      = COMBO(cb_jk, KC_LBRC),
    [CB_KL_RBRC]      = COMBO(cb_kl, KC_RBRC),
    [CB_MCOMM_LCBR]   = COMBO(cb_mcomm, KC_LCBR),
    [CB_COMMDOT_RCBR] = COMBO(cb_commdot, KC_RCBR),
    [CB_45_PSCR]      = COMBO(cb_45, KC_PSCR),
    [CB_ER_GRV]       = COMBO(cb_er, KC_GRV),
    [CB_RT_TILD]      = COMBO(cb_rt, KC_TILD),
    [CB_YU_SLSH]      = COMBO(cb_yu, KC_SLSH),
};

/*
 * No combos while Nav is on. Its game keys must react at once (a key that is part of a
 * combo waits for its partner first), and Q E R sit side by side there, so E+R would
 * type a backtick.
 */
bool combo_should_trigger(uint16_t combo_index, combo_t *combo, uint16_t keycode, keyrecord_t *record) {
    return !IS_LAYER_ON(_NAV);
}

/*
 * Which layers are locked on (Layer Lock), one bit per layer. Only the half plugged into
 * USB knows this, so it is copied to the other half, which needs it to colour its Lock key.
 */
static layer_state_t locked_layers_shared = 0;

bool layer_lock_set_user(layer_state_t locked_layers) {
    locked_layers_shared = locked_layers;
    return true;
}

static void locked_layers_receive(uint8_t in_buflen, const void *in_data, uint8_t out_buflen, void *out_data) {
    if (in_buflen == sizeof(locked_layers_shared)) {
        memcpy(&locked_layers_shared, in_data, sizeof(locked_layers_shared));
    }
}

void housekeeping_task_user(void) {
    static layer_state_t sent      = 0;
    static uint32_t      last_sync = 0;

    if (!is_keyboard_master()) {
        return;
    }
    /* Send on a change, and repeat twice a second: that covers a lost message or a replugged half. */
    if (locked_layers_shared != sent || timer_elapsed32(last_sync) > 500) {
        sent      = locked_layers_shared;
        last_sync = timer_read32();
        transaction_rpc_send(USER_SYNC_LOCKED_LAYERS, sizeof(sent), &sent);
    }
}

static bool layer_is_locked(uint8_t layer) {
    return (locked_layers_shared & ((layer_state_t)1 << layer)) != 0;
}

/*
 * Breathing brightness, phase-shifted per key. Honors the global RGB
 * hue/saturation/brightness so the RGB control keycodes dim/tint these
 * layers too (plain rgb_matrix_set_color bypasses them).
 */
static RGB pulse_rgb(uint8_t hue, uint8_t phase) {
    uint8_t val = (uint8_t)(140 + 115 * sinf((float)(timer_read() + phase * 20) / 700.0f));
    val         = (uint8_t)((uint16_t)val * rgb_matrix_config.hsv.v / 255);
    return hsv_to_rgb((HSV){(uint8_t)(hue + rgb_matrix_config.hsv.h), rgb_matrix_config.hsv.s, val});
}

static void set_pulse(uint8_t i) {
    led_point_t p   = g_led_config.point[i];
    uint8_t     hue = (uint8_t)(p.x * 3 + p.y * 2 + timer_read() / 24);
    RGB         c   = pulse_rgb(hue, (uint8_t)(p.x + p.y));
    rgb_matrix_set_color(i, c.r, c.g, c.b);
}

static void set_solid(uint8_t i, uint8_t r, uint8_t g, uint8_t b) {
    uint8_t v = rgb_matrix_config.hsv.v;
    rgb_matrix_set_color(i, (uint8_t)((uint16_t)r * v / 255), (uint8_t)((uint16_t)g * v / 255), (uint8_t)((uint16_t)b * v / 255));
}

static void set_hue_solid(uint8_t i, uint8_t hue) {
    HSV hsv = {(uint8_t)(hue + rgb_matrix_config.hsv.h), rgb_matrix_config.hsv.s, rgb_matrix_config.hsv.v};
    RGB c   = hsv_to_rgb(hsv);
    rgb_matrix_set_color(i, c.r, c.g, c.b);
}

/* Hue per DEV/TMUX macro group, so nvim/tmux keys are told apart at a glance. */
static uint8_t dev_hue(uint16_t kc) {
    switch (kc) {
        case NV_SF ... NV_SB: case NV_SRES: return 85;   // nvim search - green
        case NV_EX ... NV_FMT:              return 128;  // nvim file/format - cyan
        case NV_GRN ... NV_GRA:             return 43;   // nvim LSP - yellow
        case NV_CIP ... NV_VIB:             return 191;  // vim text objects - purple
        case NV_SADD ... NV_SREP:           return 213;  // surround - pink
        case TM_Y ... TM_R:                 return 21;   // tmux custom binds - orange
        case TM_NEW ... TM_PREV:            return 10;   // tmux windows/splits - red-orange
        case TM_PL ... TM_PNXT:             return 170;  // tmux pane focus - blue
        default:                            return 234;  // tmux list/jump/rename - magenta
    }
}

/* Hue for layers without their own colour scheme. */
static uint8_t layer_hue(uint8_t layer) {
    switch (layer) {
        case _SYM:   return 43;
        case _MOUSE: return 170;
        default:     return 0;
    }
}

/* NUMPAD: digits rainbow-breathe, each operator has its own colour, RGB controls are grouped by colour. */
static void light_numpad_key(uint8_t led, uint16_t kc) {
    switch (kc) {
        case KC_P1 ... KC_P0:
            set_pulse(led);
            break;
        case KC_PAST:
            set_solid(led, RGB_RED);
            break;
        case KC_PPLS:
            set_solid(led, RGB_ORANGE);
            break;
        case KC_PMNS:
            set_solid(led, RGB_GREEN);
            break;
        case KC_PSLS:
            set_solid(led, RGB_BLUE);
            break;
        case KC_PDOT:
            set_solid(led, RGB_YELLOW);
            break;
        /* left-hand RGB controls */
        case RM_TOGG:
            set_solid(led, RGB_WHITE);
            break;
        case RM_NEXT: case RM_PREV:
            set_solid(led, RGB_CYAN);
            break;
        case RM_HUEU: case RM_HUED:
            set_pulse(led);
            break;
        case RM_SATU: case RM_SATD:
            set_solid(led, RGB_MAGENTA);
            break;
        case RM_VALU: case RM_VALD:
            set_solid(led, RGB_ORANGE);
            break;
        case RM_SPDU: case RM_SPDD:
            set_solid(led, RGB_YELLOW);
            break;
        default:  // effect presets and anything added later
            set_solid(led, RGB_PURPLE);
            break;
    }
}

/* NAV: F-keys rainbow-breathe, arrows run green -> red, game keys are coloured by group. */
static void light_nav_key(uint8_t led, uint16_t kc) {
    switch (kc) {
        case KC_F1 ... KC_F12:
            set_pulse(led);
            break;
        case KC_LEFT:
            set_hue_solid(led, 85);  // green
            break;
        case KC_DOWN:
            set_hue_solid(led, 57);
            break;
        case KC_UP:
            set_hue_solid(led, 28);
            break;
        case KC_RGHT:
            set_hue_solid(led, 0);  // red
            break;
        case KC_HOME:
            set_solid(led, RGB_PURPLE);
            break;
        case KC_VOLU: case KC_VOLD:
            set_solid(led, RGB_WHITE);
            break;
        /* game keys */
        case KC_W: case KC_A: case KC_S: case KC_D:  // movement
            set_solid(led, RGB_CYAN);
            break;
        case KC_LSFT: case KC_LCTL: case KC_LALT: case KC_TAB: case KC_SPC:  // modifiers, Tab, Space
            set_solid(led, RGB_MAGENTA);
            break;
        default:  // the other game letters
            set_solid(led, RGB_ORANGE);
            break;
    }
}

/* Colours one key of `layer`. `kc` is what that key does on the layer. */
static void light_key(uint8_t layer, uint8_t led, uint16_t kc) {
    if (kc == KC_TRNS || kc == KC_NO) {
        rgb_matrix_set_color(led, RGB_OFF);
        return;
    }
    if (kc == QK_LLCK) {  // Lock key: white while the layer is only held, red once it is locked on
        if (layer_is_locked(layer)) {
            set_solid(led, RGB_RED);
        } else {
            set_solid(led, RGB_WHITE);
        }
        return;
    }
    switch (layer) {
        case _NUMPAD:
            light_numpad_key(led, kc);
            break;
        case _NAV:
            light_nav_key(led, kc);
            break;
        case _ALT:
            set_pulse(led);
            break;
        default: {
            /* DEV / TMUX: one hue per macro group. Other layers: one hue per layer. */
            uint8_t hue = ((layer == _DEV || layer == _TMUX) && kc >= DEV_FIRST && kc <= DEV_LAST) ? dev_hue(kc) : layer_hue(layer);
            RGB     c   = hsv_to_rgb((HSV){(uint8_t)(hue + rgb_matrix_config.hsv.h), rgb_matrix_config.hsv.s, (uint8_t)(200 * (uint16_t)rgb_matrix_config.hsv.v / 255)});
            rgb_matrix_set_color(led, c.r, c.g, c.b);
            break;
        }
    }
}

/*
 * Per-layer lighting. The base layer keeps the normal RGB effect (by default a rainbow wave
 * travelling left to right, see keyboard_post_init_user). On any other layer every
 * key that does something there lights up and the rest go dark. The colour is chosen from
 * what the key does, looked up by key position, so the lights stay right when keys move:
 *   NUMPAD: digits rainbow-breathe, * red, + orange, - green, / blue, . yellow,
 *           left-hand RGB controls grouped by colour
 *   NAV:    F-keys rainbow-breathe, arrows green -> red, movement keys cyan,
 *           modifiers / Tab / Space magenta, other game letters orange
 *   ALT:    every key on the layer rainbow-breathes
 *   DEV / TMUX: one colour per macro group
 *   Lock key (NAV, NUMPAD): white, red while the layer is locked on
 * All colours follow the global brightness, so the RGB keys on NUMPAD dim them too.
 */
bool rgb_matrix_indicators_advanced_user(uint8_t led_min, uint8_t led_max) {
    uint8_t layer = get_highest_layer(layer_state);

    if (layer == _BASE) {
        return true;
    }
    for (uint8_t row = 0; row < MATRIX_ROWS; row++) {
        for (uint8_t col = 0; col < MATRIX_COLS; col++) {
            uint8_t led;
            if (!rgb_matrix_map_row_column_to_led(row, col, &led) || led < led_min || led >= led_max) {
                continue;
            }
            light_key(layer, led, keymap_key_to_keycode(layer, (keypos_t){.row = row, .col = col}));
        }
    }
    return true;
}

/* nvim macros leave insert/visual mode first so they work from anywhere. */
static void nv(const char *keys) {
    tap_code(KC_ESC);
    send_string(keys);
}

/* tmux prefix is C-b; small gap so tmux sees it as a separate key. */
static void tm(const char *keys) {
    tap_code16(C(KC_B));
    wait_ms(30);
    send_string(keys);
}

static void tm_key(uint8_t kc) {
    tap_code16(C(KC_B));
    wait_ms(30);
    tap_code(kc);
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    if (!record->event.pressed) {
        return !(keycode >= DEV_FIRST && keycode <= DEV_LAST) && keycode != MACRO_0 && keycode != MACRO_2;
    }
    switch (keycode) {
        case MACRO_0:    tap_code16(MEH(KC_X)); return false;
        case MACRO_2:    tap_code16(MEH(KC_Z)); return false;

        case NV_SF:      nv(" sf");      return false;  // telescope files
        case NV_SG:      nv(" sg");      return false;  // live grep
        case NV_SW:      nv(" sw");      return false;  // grep word under cursor
        case NV_RR:      nv(" rr");      return false;
        case NV_SB:      nv("  ");       return false;  // <leader><leader> buffers
        case NV_SRES:    nv(" sr");      return false;  // resume last search
        case NV_EX:      nv(":Ex\n");    return false;  // vim netrw
        case NV_WQ:      nv(":wq\n");    return false;  // vim
        case NV_W:       nv(":w\n");     return false;  // vim
        case NV_QB:      nv(":q!\n");    return false;  // vim, quit discarding changes
        case NV_FMT:     nv(" f");       return false;  // conform format
        case NV_GRN:     nv("grn");      return false;  // LSP rename
        case NV_GRD:     nv("grd");      return false;  // LSP definition
        case NV_GRR:     nv("grr");      return false;  // LSP references
        case NV_GRA:     nv("gra");      return false;  // LSP code action
        case NV_CIP:     nv("ci(");      return false;  // vim
        case NV_CIQ:     nv("ci\"");     return false;  // vim
        case NV_CIB:     nv("ci{");      return false;  // vim
        case NV_VIP:     nv("vi(");      return false;  // vim
        case NV_VIB:     nv("vi{");      return false;  // vim
        case NV_SADD:    nv("saiw");     return false;  // mini.surround, then type the char
        case NV_SDEL:    nv("sd");       return false;
        case NV_SREP:    nv("sr");       return false;

        case TM_Y:       tm("y");        return false;  // tmux_browser.sh
        case TM_S:       tm("s");        return false;  // session switcher
        case TM_D:       tm("d");        return false;  // es.sh
        case TM_R:       tm("r");        return false;  // newfile.sh
        case TM_NEW:     tm("c");        return false;
        case TM_KILL:    tm("x");        return false;
        case TM_VSPL:    tm("%");        return false;
        case TM_HSPL:    tm("\"");       return false;
        case TM_ZOOM:    tm("z");        return false;
        case TM_COPY:    tm("[");        return false;
        case TM_NEXT:    tm("n");        return false;
        case TM_PREV:    tm("p");        return false;
        case TM_PL:      tm_key(KC_LEFT);  return false;
        case TM_PD:      tm_key(KC_DOWN);  return false;
        case TM_PU:      tm_key(KC_UP);    return false;
        case TM_PR:      tm_key(KC_RGHT);  return false;
        case TM_PNXT:    tm("o");        return false;
        case TM_LIST:    tm("w");        return false;
        case TM_W1:      tm("1");        return false;
        case TM_W2:      tm("2");        return false;
        case TM_W3:      tm("3");        return false;
        case TM_W4:      tm("4");        return false;
        case TM_W5:      tm("5");        return false;
        case TM_REN:     tm(",");        return false;
    }
    return true;
}

/*
 * Saved settings from an older firmware (VIA/Vial data, or a different default
 * effect) survive in EEPROM. Wipe them once and select the default effect: a
 * rainbow wave that travels left to right across both halves. This runs only on
 * the first boot after flashing; afterwards RM_NEXT/RM_PREV etc. persist normally.
 * Change EECONFIG_EPOCH to make it run once more.
 */
#define EECONFIG_EPOCH 0x776F0007

void keyboard_post_init_user(void) {
    transaction_register_rpc(USER_SYNC_LOCKED_LAYERS, locked_layers_receive);

    if (eeconfig_read_user() != EECONFIG_EPOCH) {
        eeconfig_init();
        eeconfig_update_user(EECONFIG_EPOCH);
        rgb_matrix_enable_noeeprom();
        rgb_matrix_mode_noeeprom(RGB_MATRIX_CYCLE_LEFT_RIGHT);
    }
}
