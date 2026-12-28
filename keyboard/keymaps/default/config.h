/* SPDX-License-Identifier: GPL-2.0-or-later */

#pragma once

/* Keep the slave half's layer state in sync so its RGB can follow layers. */
#define SPLIT_LAYER_STATE_ENABLE

#define DYNAMIC_KEYMAP_LAYER_COUNT 8

/* Lets the keymap switch combos off on a layer (combo_should_trigger in keymap.c). */
#define COMBO_SHOULD_TRIGGER

/* Extra message between the halves: which layers are locked on (see keymap.c). */
#define SPLIT_TRANSACTION_IDS_USER USER_SYNC_LOCKED_LAYERS
