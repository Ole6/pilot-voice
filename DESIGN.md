---
name: Readback
description: A cockpit ACARS printer that reads your radio configuration back on a strip of thermal paper.
colors:
  housing: "#2A2D2B"
  housing-edge: "#1A1C1B"
  key-face: "#323633"
  key-face-hover: "#3B403C"
  key-down: "#1E201F"
  slot: "#0E0F0E"
  on-housing: "#E9E6DC"
  on-housing-soft: "#9C9E97"
  lamp-ready: "#D9D5C8"
  paper: "#F2F0E9"
  paper-hover: "#E4E1D7"
  ink: "#1C1E1D"
  ink-soft: "#62645F"
  hairline: "#C9C6BB"
  amber: "#E0A100"
  errata: "#C8322B"
  errata-on-housing: "#EE6B62"
typography:
  status:
    fontFamily: "Red Hat Mono"
    fontSize: "13px"
    fontWeight: 700
    letterSpacing: "2px"
  wordmark:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 500
    letterSpacing: "4px"
  key:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 600
    letterSpacing: "1.2px"
  rule-heading:
    fontFamily: "Red Hat Mono"
    fontSize: "10px"
    fontWeight: 600
    letterSpacing: "1.4px"
  field:
    fontFamily: "Red Hat Mono"
    fontSize: "12px"
    fontWeight: 500
    letterSpacing: "0.8px"
  field-number:
    fontFamily: "Red Hat Mono"
    fontSize: "10px"
    fontWeight: 700
  row-label:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 500
    letterSpacing: "1px"
  body:
    fontFamily: "Red Hat Mono"
    fontSize: "12px"
    fontWeight: 400
    letterSpacing: "0.2px"
  body-small:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 400
    letterSpacing: "0.2px"
  log:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 400
    letterSpacing: "0.6px"
  stamp:
    fontFamily: "Red Hat Mono"
    fontSize: "11px"
    fontWeight: 700
    letterSpacing: "2px"
  scale-end:
    fontFamily: "Red Hat Mono"
    fontSize: "10px"
    fontWeight: 400
    letterSpacing: "1px"
rounded:
  none: "0px"
  key: "3px"
spacing:
  hairline: "1px"
  key-gap: "6px"
  label-gap: "10px"
  row: "12px"
  housing-x: "18px"
  housing-y: "14px"
  paper-edge: "14px"
  paper-inset: "22px"
  label-column: "92px"
components:
  housing-key:
    backgroundColor: "{colors.key-face}"
    textColor: "{colors.on-housing-soft}"
    typography: "{typography.key}"
    rounded: "{rounded.key}"
    height: "30px"
  housing-key-hover:
    backgroundColor: "{colors.key-face-hover}"
    textColor: "{colors.on-housing}"
  housing-key-down:
    backgroundColor: "{colors.key-down}"
    textColor: "{colors.on-housing}"
  housing-key-accent:
    backgroundColor: "{colors.key-face}"
    textColor: "{colors.on-housing}"
    typography: "{typography.key}"
    rounded: "{rounded.key}"
    height: "30px"
  field-key:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.field}"
    rounded: "{rounded.none}"
    height: "30px"
  field-key-hover:
    backgroundColor: "{colors.paper-hover}"
    textColor: "{colors.ink}"
  field-key-latched:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
  field-key-unavailable:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-soft}"
  combo-box:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.field}"
    rounded: "{rounded.none}"
    padding: "4px 26px 4px 8px"
  menu-item-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    padding: "6px 22px 6px 26px"
  status-mark-ok:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    width: "78px"
    height: "20px"
---

# Design System: Readback

## Overview

**Creative North Star: "The ACARS Printer"**

Readback is a native Windows window drawn as a cockpit printer: a matte grey housing with a lamp, a status word and moulded keys, and below it a strip of thermal paper fed out of a dark slot and torn off at the bottom. Configuration is not shown in a settings dialog; it is printed back, the way an ACARS printer prints a clearance. Every control on the paper is something a printer could put there: ruled fields, tick boxes, a ruled scale, a row of level cells, a rubber stamp, a running log.

The window is small, dense and fixed-width (main 500px, setup 620px). It is visited briefly before a session and then left in the tray, so the configuration has to read at a glance: the latched field is black, the unavailable field is struck through, the problem is stamped in red. Two worlds sit on top of each other and never mix: the housing carries light legends on dark grey, the paper carries thermal black on cream.

The Windows caption is painted into the housing (DWM immersive dark mode, housing caption, on-housing caption text, housing-edge border), so the title bar reads as the top of the printer body, not as a foreign frame.

**Key Characteristics:**
- Two surfaces only: dark housing above, thermal paper below, joined by a black paper slot.
- One face, Red Hat Mono, bundled; printed labels, fields and log lines are all caps.
- Two inks on paper plus two signals: amber for live, red for problems.
- Square, hairline-ruled fields that share their borders; selection is a solid black fill.
- Motion is mechanical: paper feeds, lines print character by character.

## Colors

A near-neutral cockpit grey and a warm cream paper, with exactly two saturated signals.

### Primary
- **Transmit Amber** (amber): the single live signal. The ON AIR lamp and status word, the latched bar on a section key, the hot cells of the level meter (above -12 dBFS), and every keyboard focus ring on both surfaces. 6.1:1 on the housing.

### Secondary
- **Errata Red** (errata): the stamp on paper. The ERRATA stamp and its message text, the fault lamp, the MISSING status mark in setup. 4.7:1 on paper.
- **Errata Red, Housing Cut** (errata-on-housing): the same signal lifted for the dark housing, used only for the status word when the state is a problem (errata itself would be 2.6:1 there; this is 4.6:1). It never appears on paper.

### Neutral
- **Cockpit Grey** (housing): the printer body, the area around the paper, and the Windows caption.
- **Housing Shadow** (housing-edge): the key skirt under each moulded key, the housing's bottom edge, the window border.
- **Key Face / Key Face Lit / Key Pressed** (key-face, key-face-hover, key-down): the three faces of a moulded housing key at rest, under the pointer, and pressed.
- **Slot Black** (slot): the paper slot slit and the lamp's bezel hole.
- **Legend White** (on-housing): text printed on the housing when lit or active; the status word at rest.
- **Legend Grey** (on-housing-soft): unlatched key legends and the READBACK wordmark. 5.1:1 on the housing.
- **Lamp Paper-White** (lamp-ready): the ready lamp. Lit but deliberately colourless, so the only coloured lamps are amber (transmitting) and red (fault).
- **Thermal Paper** (paper): the strip, tooltips, menus, combo popups.
- **Paper Pressed** (paper-hover): hover fill of a printed field and a combo box.
- **Thermal Black** (ink): all printed text, field rules, the latched field fill, the scale index, the rule a heading sits on. 14.7:1 on paper.
- **Light Strike** (ink-soft): the same ink printed lighter. Row labels, hints, older log lines, scale end labels, struck-through text of unavailable fields. 5.3:1 on paper.
- **Hairline** (hairline): unruled divider lines, unavailable field borders, inactive scale ticks, unlit level cells, scrollbar track edge.

### Named Rules
**The Two Inks Rule.** Paper carries ink and ink-soft only. Colour on paper means a signal: amber is live, red is wrong. Nothing decorative is ever coloured.

**The No Third Signal Rule.** The ready state is lit lamp-ready, not green. A status that is not live and not broken has no colour.

**The Housing Red Rule.** Errata red on the housing is always errata-on-housing; errata stays the stamp on paper. They are one signal in two exposures, never two meanings.

## Typography

**Display Font:** Red Hat Mono (bundled, loaded at startup)
**Body Font:** Red Hat Mono
**Label/Mono Font:** Red Hat Mono

**Character:** One monospace face throughout, set in pixel sizes with hinting off so it renders like a thermal print head. Hierarchy comes from weight and letter spacing, not size: the whole ramp spans 10px to 13px.

### Hierarchy
- **Status** (Bold 700, 13px, 2px tracking, caps): the status word in the housing and the setup window's title.
- **Wordmark** (Medium 500, 11px, 4px tracking, caps): READBACK on the housing, legend grey.
- **Key** (DemiBold 600, 11px, 1.2px tracking, caps): housing key legends.
- **Rule Heading** (DemiBold 600, 10px, 1.4px tracking, caps): section headers set into a printed rule, with the Zulu time on the right ("RADIO ——— 1432Z").
- **Field** (Medium 500, 12px, 0.8px tracking, caps): printed field labels, combo text.
- **Field Number** (Bold 700, 10px): the digit in a numbered field (flight phase 1 to 6).
- **Row Label** (Medium 500, 11px, 1px tracking, caps, ink-soft): the left label column.
- **Body** (Regular 400, 12px, 0.2 to 0.3px tracking, mixed case): hints, errata text, checklist rows, checkbox labels, Discord steps.
- **Body Small** (Regular 400, 11px, 0.2px tracking, mixed case, ink-soft): secondary notes under a checklist item.
- **Log** (Regular 400, 11px, 0.6px tracking, caps): print log lines, prefixed with Zulu time.
- **Stamp** (Bold 700, 11px, 2px tracking, caps): the ERRATA / NOTE rubber stamp. Setup status marks use the same voice at 10px, 1.6px tracking.
- **Scale End** (Regular 400, 10px, 1px tracking, caps, ink-soft): the end labels under a printed scale.

### Named Rules
**The Printed Caps Rule.** What the printer prints is caps: labels, fields, keys, headings, the log, stamps. Sentences a person must read are mixed case: hints, errata text, checklist and checkbox labels. A line longer than a field is a sentence.

**The One Face Rule.** Red Hat Mono is the only face. Distinguish by weight (400/500/600/700) and tracking, never by a second family.

## Layout

A fixed-width vertical stack: housing on top (lamp, status word, wordmark and power key on one line; section keys on a second line, 6px apart), a 10px paper slot, then the paper strip filling the rest. The housing is padded 18px horizontally and 14px from the top. The paper is inset 14px from the window edge on each side, and its content a further 22px, so printed matter sits 36px from the window edge.

On paper, content is a two-column grid: a 92px label column in ink-soft and a stretching control column, 10px apart horizontally and 12px between rows (tighter, 6 to 10px, on the dense sound and setup lists). Each section opens with a heading rule and 14px of air; the foot of the strip is a dashed hairline, the errata line, and the print log (three lines in the main window, four in setup).

The IN GAME block lists the global hotkeys (Ctrl + left Alt + digit) as a printed two-column table: combination in ink, meaning in ink-soft. It belongs on the RADIO section because role and phase are changed during play from inside the game, without switching windows.

### Named Rules
**The Shared Rule Rule.** Adjacent printed fields share a single 1px rule; rows of a field grid line up their rules across rows. Fields never float apart with gaps between them.

## Elevation & Depth

Depth is physical and minimal, never decorative. The housing is flat. Housing keys stand on a 1.5px skirt in housing-edge and drop 1px when pressed. The paper casts an unblurred 2px shadow (black at 24%) onto the housing and darkens for its first 12px where it curls out of the slot (black 16% to 0). The lamp is a radial gradient in a slot-black bezel. Everything on the paper is flat print.

### Shadow Vocabulary
- **Key Skirt** (housing-edge, offset 0 1.5px, radius 3px): under every housing key.
- **Paper Cast** (0 2px 0 rgba(0,0,0,0.24), following the torn outline): the strip on the housing.
- **Slot Curl** (linear 0 to 12px, rgba(0,0,0,0.16) to transparent): top of the strip.

### Named Rules
**The Flat Print Rule.** Nothing printed on the paper has a shadow, gradient or radius. Depth belongs to the housing and the paper itself.

## Shapes

The paper world is square: 0px radius on fields, combo boxes, menus, tooltips, tick boxes and status marks, all drawn with 1px rules. The housing world is moulded: keys at 3px radius. The paper strip has one signature silhouette, a torn tear-bar bottom edge in 6px steps, alternating 3px and 1.2px deep. Dashed hairlines (3px on, 3px off) mark the tear-off foot of each section.

## Components

### Housing Keys
Moulded, tactile keys on the printer body.
- **Shape:** gently rounded (3px), 30px tall, legend centred, at least 64px wide.
- **Default:** key-face with legend grey text.
- **Hover / Pressed:** key-face-hover with legend white; pressed is key-down, dropped 1px onto its skirt.
- **Latched (section keys):** legend white, raised 2px, with a 2px amber bar along the bottom inset 10px from each side.
- **Accent (POWER, RUN):** legend white at rest; no colour fill.
- **Focus:** 1.5px amber ring inset 1px.
- **Disabled:** legend dims to a muted grey on the unchanged face.

### Printed Fields
Square, hairline-ruled fields printed on the strip; the primary control.
- **Shape:** square, 30px tall, 1px ink rules shared with neighbours.
- **Default / Hover:** paper with ink text; hover fills paper-hover.
- **Latched:** solid ink fill, paper text.
- **Unavailable:** hairline rules, ink-soft text struck through (aircraft and phase when the role is ATC).
- **Numbered:** a bold 10px digit sits 7px from the left edge; the label centres in the remainder.
- **Focus:** 2px amber rectangle inset 1.5px.
- **Groups:** an exclusive row (FieldGroup) or an even grid (FieldGrid, 3 columns for flight phases). Arrow keys move and select within a group. Action fields (key_row) use the same shape, non-latching.

### Inputs / Fields
- **Combo box:** transparent on paper, 1px ink border, square, 12px text; hover paper-hover; focus a 2px amber border. The popup is paper with an ink border; the selected item inverts to ink with paper text.
- **Check field:** a 14px square ink box with an ink X when ticked, label in mixed-case body to the right at 24px; wraps. Disabled: hairline box, struck-through ink-soft label. Focus: 2px amber square 2px outside the box.
- **Printed scale:** a ruled scale of 41 ticks (9px every tenth, 6px every fifth, 3px otherwise); ticks up to the value print in ink, the rest in a darkened hairline. A black index triangle and 2px stem mark the value. Label left, live readout right (DemiBold, mixed case), end labels below. Focus: 2px amber box around the index.

### Navigation
Three latched housing keys (RADIO / SOUND / SETUP) on the second housing line, also on Ctrl+1/2/3. The paper's heading rule reprints with the section name and the current Zulu time.

### Status Lamp
An 18px recessed lamp: slot-black bezel, 11px lens with a radial gradient. Off is an unlit grey lens; ready is lamp-ready; on air is amber; fault is errata. The status word beside it follows: legend white for off and ready, amber on air, errata-on-housing for a problem.

### Errata Line
A rubber stamp, rotated -4 degrees, 76 by 22px with a 1.6px border: ERRATA in errata red for errors (message text in errata red), NOTE in ink for warnings. Plain info messages print as ink text with no stamp. A FIX field appears beside fixable errors.

### Level Meter
40 printed cells with 2px gaps, 14px tall. Lit cells are ink, the top fifth (above -12 dBFS) amber; the decaying peak cell is ink-soft; unlit cells are a 2px hairline baseline.

### Print Log
The newest three or four lines the printer has put out, Zulu-time prefixed, caps. The newest line is ink, older ones ink-soft. A new line prints one character every 22ms.

### Status Marks (setup)
A 78 by 20px code in a fixed column: OK is a solid ink field with paper text; MISSING is a 1.4px errata-red box; NOTE is a 1px ink box; pending is a dashed hairline box.

### Paper Feed
Switching section feeds the new page out of the slot: it slides down from -36px to rest in 200ms, OutExpo. It is skipped entirely when Windows "Show animations" is off.

## Do's and Don'ts

### Do:
- **Do** keep the two surfaces separate: housing colours (housing, key faces, on-housing) never appear on paper, paper inks never on the housing.
- **Do** show selection as a solid ink fill with paper text, and unavailability as hairline rules with struck-through ink-soft text.
- **Do** use amber for every focus indicator, on both surfaces (1.5px on housing keys, 2px on paper).
- **Do** use errata-on-housing for any red on the dark housing and errata for red on paper.
- **Do** print labels, fields, headings and log lines in caps; set hints, messages, checklist and checkbox labels in mixed case.
- **Do** open each paper section with a heading rule carrying the section name left and the Zulu time right.
- **Do** honour Windows "Show animations": skip the paper feed when it is off.

### Don't:
- **Don't** introduce a third signal colour; the ready lamp is lamp-ready, not green, and nothing is blue.
- **Don't** colour anything on the paper that is not live (amber) or wrong (errata).
- **Don't** round, shadow or gradient anything printed on the paper; radius belongs to housing keys only.
- **Don't** separate adjacent printed fields with gaps; they share one rule.
- **Don't** add a second typeface or rely on size jumps for hierarchy; the ramp stays within 10 to 13px.
- **Don't** use stock Qt sliders, tabs or group boxes; they are the grey settings dialog this world replaces.
