# thumb-lens — France

A one-file touch prototype: a map of France where a **lens opens above your thumb**.

Hold a finger on a department and the map stays still while a card above your thumb shows that
department's shape, population, area, density and prefecture. Slide across departments to preview
them; lift your thumb and the lens freezes in place. Tap the frozen lens (or press *Release*) to put
it away. *List* applies the same idea to the 101 department names in tiny type.

- Live: https://thumb-lens.apps.blueocean.monster
- Repo: https://github.com/laurentHYZ/thumb-lens

## How it behaves

- A visible ring cursor marks the target 46px **above** the thumb, so the department being previewed
  is never hidden under your finger (the reason Paris was impossible to aim at). The lens opens
  above the ring; the hand keeps holding the stem below it.
- One `pointerdown` anywhere on the map or the list starts a preview; `pointermove` retargets it;
  `pointerup` freezes it. A new touch anywhere replaces the frozen card. Overseas tiles and list
  rows are targeted directly, without the ring, since they are buttons rather than geometry.
- Once a lens is frozen, two actions unfold inside the card: **Hotels** (Booking.com search for the
  department) and **Directions** (Google Maps, destination = its prefecture). They are real external
  links — nothing is booked or stored. Tapping the card outside the buttons dismisses it.
- The lens is `position:fixed`, placed above the touch point (and flipped below when there is no
  room), so it never sits under the thumb.
- No layout shift: only the department under the finger is highlighted, plus the lens itself.
- Map is 96 metropolitan departments drawn from GeoJSON in a Lambert conformal conic projection;
  the five overseas departments sit in their own inset row and are equally previewable.
- List reflows to 2–6 columns depending on width, with type sized to the row height — small on
  purpose: the lens is the magnifier.

## Circular menu (long-press)

Press and hold on the map for ~0.4 s without moving: the card gives way to a four-wedge radial
menu centred on your thumb, with a label pill above it (the centre of the menu is under the thumb,
so labels never live there). Glide the thumb over a wedge — the pill names it — and lift to run it:
**Hotels** (Booking), **Directions** (Maps), **Share** (Web Share API), **Copy** (department name
and code). Lifting on the hub cancels and brings the frozen card back. Opening it uses the pointer
capture already on the stage; the menu itself is `pointer-events:none`.

## Circle mode

A third mode (`Circle`) demonstrates the thumb pattern on a decision tree instead of a map: one
question per screen, answers as 84 px circles on a fan above the thumb (5 → a 128° arc, 2 → 56°),
answers accumulate as chips, ← goes back one step, and the last answer lands on a summary card
with a "Start over". Demo tree: dine in / takeaway → party size or wait → service or ready time →
preference. No order is sent.

## Glide mode

The fourth mode is one continuous gesture: press anywhere in the stage (the dashed circle marks the
thumb rest), a four-way fan of answers opens around the press point, and holding an answer for
310 ms drills into its children — the ring re-centres on the thumb, so the next level always fans
out in front of it. Final answers commit on lift. Returning to the centre hub goes back one level
(and closes at level 0). The dwell is drawn as a ring closing on the answer you are holding.

## Data

All figures are live data, no hard-coded facts:

- Population — sum of commune populations, `geo.api.gouv.fr` (INSEE).
- Area — sum of commune `surface` (hectares), same API.
- Density — population ÷ area.
- Prefecture and region — `geo.api.gouv.fr` (`chefLieu`, `region`).
- Boundaries — [france-geojson](https://github.com/gregoiredavid/france-geojson), simplified for
  metropolitan France, 3-decimal coordinates for the overseas insets.

`index.html` is generated: `build.py` reads the four data files in this repo and writes a single
self-contained page (no build step, no external requests at runtime).

## Run locally

```bash
python3 -m http.server 8765        # serve this directory, then open http://localhost:8765/
python3 build.py                  # regenerate index.html from data + template.html
./fetch-data.sh                   # refresh the data files from the APIs
```

## Deploy

Dockerfile + nginx, deployed by Coolify (project *Blue Ocean*, app `thumb-lens`, domain
`thumb-lens.apps.blueocean.monster`, port 80, health check `/`). Push to `main` to redeploy.
