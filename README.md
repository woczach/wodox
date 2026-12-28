# wodox

A 56-key split ergonomic keyboard: low-profile Kailh Choc switches, a splayed column layout, per-key RGB and RP2040 controllers. It runs QMK with layers for nvim and tmux. The PCB is reversible, so one design builds both halves. Inspired by the [Redox keyboard](https://github.com/mattdibi/redox-keyboard).

![wodox, both halves lit](docs/photos/wodox-top.jpg)

<table>
  <tr>
    <td><img src="docs/photos/wodox-angle.jpg" alt="Left half, thumb cluster close up"></td>
    <td><img src="docs/photos/wodox-desk.jpg" alt="wodox on the desk with the ProtoArc T1 Plus touchpad in its stand between the halves"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/photos/wodox-rgb-dark.jpg" width="420" alt="Per-key RGB in the dark"></td>
  </tr>
</table>

## Features

**Hardware**

- **56 keys, 28 per half.** Five main columns of four keys, an inner column of two and a six-key thumb cluster.
- **Splayed, staggered columns.** Each column is rotated to follow the hand (outer and pinky 5°, ring 3°, middle 0°, index −2°, inner −3°). The thumb fan is rotated −15°. Spacing is Choc-native: 18 × 17 mm.
- **Hot-swap Kailh Choc v1 sockets.** You can change switches without soldering.
- **Per-key RGB.** Each key has an SK6812 MINI-E LED, 56 in total.
- **Reversible PCB.** One board design, populated on opposite faces for the left and right halves.
- **Controllers.** Each half has a Waveshare RP2040-Matrix with USB-C. The halves talk over a TRRS cable.
- **3D-printed case.** A switch-plate top frame and a bottom tray per half, joined with M3 screws into heat-set inserts. Each half is turned 15° inward and tilted 6°, with the tilt printed into the bottom.
- **Integrated touchpad stand.** A printed stand for a ProtoArc T1 Plus touchpad sits between the halves and tilts the touchpad towards you. Two tabs on each half's bottom slot into the stand and are screwed in, so the keyboard and touchpad form one unit. Finger scoops at the front and back let you lift the touchpad out.

**Firmware (QMK)**

- **Home-row mods.** Ctrl on A, F and J, Shift on G and H, and GUI on `;`. Alt sits one row down: left Alt on B and right Alt on N.
- **nvim layer.** Telescope search, LSP actions, text objects, mini.surround and `:w`/`:wq`/`:q!`. Each macro sits on its mnemonic letter.
- **tmux layer.** Prefix (`C-b`) macros for windows 1–5, splits, pane focus, zoom, copy mode and the session switcher.
- **Layer lock.** Nav and Numpad can be locked on, so they stay active without holding a key (see [Layer lock](#layer-lock)).
- **Game keys.** The left hand of the Nav layer is a game pad: movement, Space, Shift, Ctrl and the usual letters (see [Game keys](#game-keys)).
- **Combos for brackets and symbols.** Adjacent key pairs, listed under [Combos](#combos).
- **Per-layer lighting.** Each layer lights only the keys it uses, and colours mark what they do (details under [Lighting](#lighting)).
- **Static keymap.** There's no VIA or Vial; everything is compiled in. The diagram below is generated from the keymap with [keymap-drawer](https://github.com/caksoylar/keymap-drawer).

## Keymap

![wodox keymap](keymap-drawer/wodox.svg)

| Layer | How to reach it | What's on it |
|---|---|---|
| Base | — | QWERTY, home-row mods, Alt on B and N, PgUp/PgDn and `-`/`=` on the inner columns, Home/End on the right thumbs |
| Dev | Tap (next key only) or hold the left thumb ♥ key | nvim macros: `<leader>sf/sg/sw/sr`, `grd/grr/grn/gra`, `ci( ci" ci{ vi( vi{`, surround add/delete/replace, `:w :wq :q! :Ex`, format |
| Tmux | Tap (next key only) or hold the left thumb key next to Esc | tmux macros: windows 1–5, splits, pane focus on HJKL, next/previous window, zoom, kill, rename, copy mode |
| Alt | Hold Tab | Alt+1…5, Alt+Shift+1…5, Alt+Q, Alt+Z…B, Alt+`;`, Alt+arrows on the right thumbs, Meh+X and Meh+Z on the PgUp and PgDn keys |
| Nav | Hold Esc, Enter or the `'` thumb key. Tap `/` while holding to lock it | Arrows on HJKL, F1–F12, volume, Home, game keys on the left hand |
| Numpad | Hold V or the `\` thumb key. Tap B while holding to lock it | Numpad on the right hand, RGB controls on the left hand |

The full keymap is in [`keyboard/keymaps/default/keymap.c`](keyboard/keymaps/default/keymap.c).

### Layer lock

Nav and Numpad can stay on without a key being held. While you hold the layer, tap its Lock key. Tap the same key again to go back to normal typing.

| Layer | Lock key |
|---|---|
| Nav | `/` |
| Numpad | B |

While a layer is locked, the keys that normally hold it still type when tapped, so Enter, Esc and `'` work as usual. The Lock key is lit white while the layer is only held and red once it is locked.

### Game keys

The left hand of the Nav layer is laid out for games. Lock Nav with `/` and the right hand is free for the mouse.

```
 F1      F2     F3     F4     F5     PgUp
 Tab     F      Q      E      R      PgDn
 Shift   A      S      W      D
 Ctrl    X      C      V      B
           Esc     M       Home
           Space   Alt     Del
```

- **Movement.** A S W D sit in a row on the S D F G keys: left, back, forward, right, the same order as h j k l in vim.
- **No hold functions.** The letters, Shift, Ctrl, Alt, Tab and Space are plain keys here, so they react at once and can be held down.
- **No combos.** Combos are switched off while Nav is on.

### Combos

| Keys | Output | | Keys | Output |
|---|---|---|---|---|
| U + I | `(` | | M + , | `{` |
| I + O | `)` | | , + . | `}` |
| J + K | `[` | | E + R | `` ` `` |
| K + L | `]` | | R + T | `~` |
| Y + U | `/` | | 4 + 5 | Print Screen |

Combos are switched off while the Nav layer is on.

### Lighting

The base layer runs the normal RGB effect. The default is a rainbow wave that travels from left to right across both halves; the RGB keys on the Numpad layer switch to other effects and change its speed and brightness. When another layer is active, the lighting switches to a layer view:

- **Dev and Tmux.** Only the keys with macros light up, coloured by group. On Dev, search is green, file/format cyan, LSP yellow, text objects purple and surround pink. On Tmux, pane focus is blue and the other groups are orange, red and magenta.
- **Nav.** The F-keys breathe in a rainbow, and the arrows run green to red from left to right. On the game side, the movement keys are cyan; Shift, Ctrl, Alt, Tab and Space are magenta; the other letters are orange.
- **Numpad.** The digits breathe; `*`, `+`, `-`, `/` and `.` each get their own colour. The RGB controls on the left hand are grouped by colour.
- **Alt.** Only the keys on the layer glow.
- **Lock keys.** White while the layer is only held, red once it is locked.

Each colour is chosen from what the key does on that layer, so the lights follow the keymap when keys move. The layer colours follow the global brightness and hue, so the RGB keys on the Numpad layer dim or tint them as well.

## PCB

A two-layer board, laid out with Ergogen and routed in KiCad. The same design is used for both halves; the right half is the board flipped over. These images are drawn from the design file ([`outputs/pcbs/main_pcb.kicad_pcb`](outputs/pcbs/main_pcb.kicad_pcb)), not photographed.

<table>
  <tr>
    <td align="center"><img src="docs/pcb/pcb-front.png" alt="PCB front side render"><br>Front</td>
    <td align="center"><img src="docs/pcb/pcb-back.png" alt="PCB back side render"><br>Back (seen from behind)</td>
  </tr>
</table>

Both copper layers together, with front traces in red and back traces in blue:

![Both copper layers of the PCB](docs/pcb/pcb-layers.png)

Close-up of the controller corner:

![Close-up of the PCB around the RP2040-Matrix](docs/pcb/pcb-detail.png)

| In the pictures | Part |
|---|---|
| Rectangular notch ringed with pads, top left | RP2040-Matrix, soldered into the notch so it sits flush |
| Five pads in a row near the top-left edge | 1×5 header: 5V, GND, 3V3, GP14, GP15 |
| Two small pad pairs next to the header | 0805 resistors |
| Pads in an outlined box on the top edge | PJ320E TRRS jack |
| Square cutout with four pads | SK6812 MINI-E LED, which sits in the cutout and shines through |
| Two pads with a diode symbol | SOD-123 diode, one per key |
| Cluster of round holes with square pads | Choc v1 switch: centre post, guide pins and hot-swap socket pads, on both faces so either half can use the board |
| Red and blue lines | Traces on the front and back copper |
| Small rings | Vias between the two layers |
| Shaded areas | Copper pours: VCC on the front, GND on the back |

To redraw the images after changing the PCB (needs pycairo):

```bash
python3 docs/pcb/render_pcb.py outputs/pcbs/main_pcb.kicad_pcb docs/pcb
```

## Build guide

### Parts (whole keyboard)

| Part | Qty | Notes |
|---|---|---|
| wodox PCB | 2 | Same board for both halves. Gerbers: [`outputs/pcbs/main_pcb-.zip`](outputs/pcbs/main_pcb-.zip). About 164 × 129 mm |
| Waveshare RP2040-Matrix | 2 | One per half |
| Kailh Choc v1 switches | 56 | |
| Kailh Choc v1 hot-swap sockets (CPG135001S30) | 56 | |
| SK6812 MINI-E LEDs | 56 | Reverse-mount, they shine up through the PCB |
| Diodes, SOD-123 (e.g. 1N4148W) | 56 | The footprint also takes through-hole diodes |
| PJ320E 3.5 mm TRRS jack | 2 | |
| 0805 resistors | 4 | Two footprints per half |
| 1×5 pin header, 2.54 mm | 2 | Optional; breaks out 5V, GND, 3V3, GP14 and GP15 |
| Choc keycaps | 56 | |
| TRRS cable and USB-C cable | 1 each | |
| M3 heat-set inserts and M3 screws | 14 each | Five per half, plus four that join the halves to the touchpad stand |
| ProtoArc T1 Plus touchpad | 1 | Optional; sits in the printed stand between the halves |
| 3D-printed case | 4 parts | [`outputs/outlines/stl/`](outputs/outlines/stl/): top and bottom, left and right |
| 3D-printed touchpad stand | 1 | Optional; export it from the OpenSCAD file (see step 1) |

### 1. Order the PCBs and print the case

Send the gerber zip to any PCB fab. Print the four STLs; the top part is the switch plate and frame, and the bottom part is the tray with the tilt wedge underneath.

The case is defined in [`outputs/outlines/wodox_board.scad`](outputs/outlines/wodox_board.scad). Export a part with OpenSCAD; `PART` is `top`, `bottom` or `touchpad`, and `SIDE` is `left` or `right`:

```bash
openscad -D 'PART="top"' -D 'SIDE="left"' -o wodox_top_left.stl outputs/outlines/wodox_board.scad
```

To print the touchpad stand:

```bash
openscad -D 'PART="touchpad"' -o wodox_touchpad.stl outputs/outlines/wodox_board.scad
```

Its pocket is 163 × 123.3 mm, sized for the ProtoArc T1 Plus. The size is set by `TP_LONG2` and `TP_LONG` in the SCAD file if you use a different touchpad.

There is also a parametric FreeCAD version in [`freecad/`](freecad/). Its dimensions live in a spreadsheet inside `wodox.FCStd`, and `wodox_build.py` rebuilds the model.

### 2. Pick a side for each half

The PCB is reversible, and the right half is a mirror of the left. Decide which face of each board is the bottom before you solder anything. The LEDs, diodes, hot-swap sockets and controller all go on the bottom face, and the switches go in from the other side.

### 3. LEDs and diodes

<img src="docs/photos/build-1-pcb-leds-diodes.jpg" width="320" align="right" alt="PCB with LEDs and diodes soldered">

Solder the 28 SK6812 MINI-E LEDs per half, body down into the PCB cutouts. Match each LED's marked corner to the silkscreen, because one LED in the wrong way round breaks the chain for every LED after it. Keep the iron cool and the contact short, since these LEDs are heat-sensitive.

Then solder the 28 diodes, with the bar on the diode matching the bar on the silkscreen (the matrix is COL2ROW).

<br clear="right">

<img src="docs/photos/build-2-solder-closeup.jpg" width="640" alt="Close-up of LED and diode joints">

### 4. Sockets, jack and controller

<img src="docs/photos/build-3-sockets-controller.jpg" width="320" align="right" alt="Hot-swap sockets and the RP2040-Matrix soldered on">

Solder the 28 hot-swap sockets and the RP2040-Matrix on the same face as the LEDs. Then add the TRRS jack, the two resistors and, if you want it, the pin header.

This is a good point to flash the firmware (see below) and check every LED and key before the board goes into the case.

<br clear="right">

### 5. Case and switches

<img src="docs/photos/build-4-plate-fit.jpg" width="320" align="right" alt="Test fit of switches in a printed plate">

Press the M3 heat-set inserts into the bottom tray with a soldering iron. Put the PCB in the tray, put the top frame over it and screw the two together. Then clip the switches through the plate into the sockets and fit the keycaps.

If you're using the touchpad stand, press its four inserts in as well. Slide the two tabs on each half's bottom into the pockets on the sides of the stand, screw them in, and drop the touchpad into the stand.

The photo shows the first test print, used to try out different switches before the final case.

<br clear="right">

## Firmware

The QMK keyboard definition lives in [`keyboard/`](keyboard/). To build it, link that folder into a QMK checkout and compile:

```bash
ln -s "$PWD/keyboard" ~/qmk_firmware/keyboards/wodox
```

```bash
qmk compile -kb wodox -km default
```

This produces `wodox_default.uf2` in the QMK folder. Flash **the same file to both halves**:

1. Put one half into its bootloader. Either hold the BOOT button on the RP2040-Matrix while plugging in USB, or hold that half's top outer key (`1` on the left, `0` on the right) while plugging it in.
2. Copy the `.uf2` onto the `RPI-RP2` drive that appears.
3. Repeat for the other half.

Plug the USB cable into the **left half**. The half on USB acts as the left half.

To redraw the keymap diagram after changing `keymap.c`, follow [`keymap-drawer/README.md`](keymap-drawer/README.md).

## Repository layout

| Path | What it is |
|---|---|
| [`config.yaml`](config.yaml) | [Ergogen](https://ergogen.xyz) layout: key positions, splay, thumb fan and PCB footprints |
| [`outputs/pcbs/`](outputs/pcbs/) | KiCad project (routed) and gerbers |
| [`outputs/outlines/`](outputs/outlines/) | Board outlines (DXF and SVG), the OpenSCAD case and its STLs |
| [`freecad/`](freecad/) | Parametric FreeCAD model of the case and the script that builds it |
| [`keyboard/`](keyboard/) | QMK keyboard definition and keymap |
| [`keymap-drawer/`](keymap-drawer/) | Keymap diagram and its build script |
| [`chocv1_size.md`](chocv1_size.md) | Choc v1 dimensions used for the plate and case |
| [`docs/photos/`](docs/photos/) | Photos in this README |
| [`docs/pcb/`](docs/pcb/) | PCB images in this README and the script that draws them |

Ergogen produces an unrouted PCB. The KiCad file in `outputs/pcbs/` holds the routing and the parts added by hand (controller, jack, header and resistors), so don't regenerate over it.

## Credits

- [Redox keyboard](https://github.com/mattdibi/redox-keyboard) by mattdibi, which inspired wodox
- [Ergogen](https://ergogen.xyz) for the layout and PCB generation
- [ceoloide's footprints](https://github.com/ceoloide/ergogen-footprints) for switches, diodes and LEDs
- [marbastlib](https://github.com/ebastler/marbastlib) for the RP2040-Matrix footprint
- [QMK](https://qmk.fm) for the firmware
- [keymap-drawer](https://github.com/caksoylar/keymap-drawer) for the keymap diagram
