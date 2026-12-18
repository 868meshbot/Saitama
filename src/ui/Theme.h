// Saitama — Theme.h
// Copyright 2026 Saitama — GPL-3.0-or-later
//
// Runtime colour palette. Call applyTheme() before ui::init() so that all
// subsequent LVGL style calls read the correct colours.

#pragma once

#include <lvgl.h>
#include <stdint.h>

namespace ops { namespace theme {

// ── Colour palette ──────────────────────────────────────────────────
// Populated by applyTheme(); read-only after that.
extern lv_color_t BG;
extern lv_color_t BG_CARD;
extern lv_color_t TEXT;
extern lv_color_t TEXT_MUTED;
extern lv_color_t ACCENT;
extern lv_color_t PRIMARY;
extern lv_color_t GREEN;
extern lv_color_t RED;
extern lv_color_t ORANGE;
extern lv_color_t BORDER;

// ── Theme selection ─────────────────────────────────────────────────
// 0 = Default (dark blue/github-inspired)
// 1 = Green   (blue and green roles swapped)
// 2 = Dracula (Dracula colour scheme)
static constexpr int THEME_COUNT = 12;
void applyTheme(uint8_t choice);

// ── Apply LVGL default theme to the display ─────────────────────────
void apply(lv_disp_t* disp);

// ── Font helpers ────────────────────────────────────────────────────
// Return the appropriate body font for the current fontExtLatin setting.
// Extended variants cover U+0020-U+017F (Basic Latin + Latin-1 Supplement
// + Latin Extended-A), enabling accented chars for most European languages,
// plus typographic dashes and quotes (U+2010-U+2027) and the euro sign.
const lv_font_t* bodyFont10();  // replaces &lv_font_montserrat_10 in message areas
const lv_font_t* bodyFont12();  // replaces &lv_font_montserrat_12 in message areas

// ── Text sanitizing ─────────────────────────────────────────────────
// Replaces 3-byte UTF-8 smart quotes/dashes with ASCII equivalents and
// strips raw control/non-printable bytes, in-place. Needed because the
// Standard Montserrat font covers only ASCII (plus degree sign and bullet),
// and mesh peer names/text can contain arbitrary or malformed bytes.
void sanitizeText(char* s);

// 3-bar signal icon from an RSSI: 3 green = strong (>= -80 dBm), 2 yellow =
// medium (>= -100), 1 red = weak. rssi >= 0 means never heard: all grey.
// Fixed colours (the green theme swaps GREEN to blue). Same bars as Show Path.
lv_obj_t* addSignalBars(lv_obj_t* parent, float rssi);

// Transparent full-width flex row for a list row's name line: the name label
// (content width, capped) followed by badges such as the favourite star.
lv_obj_t* addNameRow(lv_obj_t* parent);

// Small outlined button with a drawn speech bubble (accent colour): the
// "message this node" shortcut on list rows. Not in the input group.
lv_obj_t* addDmButton(lv_obj_t* parent);

}}  // namespace ops::theme
