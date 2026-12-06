# scene.json reference

Coordinates are art pixels (640x360 renders at x3 to 1920x1080). +y is down. Every `at` is a ground contact point: sprites are placed so their pivot sits there, and y-sorting uses it.

| Key | Shape | Notes |
|---|---|---|
| `name` | string | label only |
| `size` | `[W, H]` | art size; the Godot scale is 1920 / W |
| `period` | seconds | loop length; shaders, flicker and fireflies all repeat on it |
| `look` | object | `ambient [r,g,b]`, `moon {color, energy, height}`, `moon_reflect [x,y]`, `waterline y`, `rays 0..1`, `haze [r,g,b] 0..1`, `falling [r,g,b] 0..1` (falling leaf/petal colour), `motes bool`, `dof 0..1` |
| `ground` | object | `seed`, `base` (material name in art.MAT), `moss` (threshold, lower = more moss), `top_shadow` px, `tufts` (count of stamp tries), `leaves` rate + `leaf_pals` [5 palette names], `flower_rate`, `flowers` [[pal, [r,g,b] or null, glow]] |
| `cliff` | object or null | `poly` closed polygon of the plateau top, `height` face px, `stairs [x0,x1]`, `fall [x0,x1]` (waterfall columns) |
| `water` | object | `ponds` [polygon], `streams` [{pts, width}] (flow follows point order), `crossings` [[x0,y0,x1,y1]] |
| `paths` | list | {pts, width}; Catmull-Rom smoothed, noisy edges |
| `plazas` | list | {at, r [rx,ry], spacing, broken 0..1, runes [r,g,b] or absent, groove_pal, glyph_pal} |
| `moon_gap` | `[x,y]` or null | god-ray origin (rays start 30 px above) |
| `fog` | object | `water`, `top`, `bottom` densities, `clear` [{at, r}] holes (plazas clear automatically) |
| `trees` | list | {species oak, blossom, willow, pine, fg; at; seed; scale}; `fg` = dark foreground crown above everything |
| `props` | list | {kind, at, ...}; kinds below |
| `lights` | list | {kind point, moon_pool or firefly; at; color; energy; radius; z; flicker; phase} |
| `walker` | object | {start, radius, goals {name: [x,y]}} |

## Prop kinds (placers.py)
| Kind | Extra keys | Adds |
|---|---|---|
| `shrub`, `holly` | r [rx,ry], flowers pink/violet/gold, seed | ellipse collision |
| `fern` | r, seed | |
| `tuft` | bloom blue/violet/mint, heads, size, seed | |
| `reeds` | n, seed | |
| `mushrooms` | seed | mint point light |
| `lantern`, `stone_lantern` | color, energy, radius, halo, seed | warm light + halo |
| `hokora` | color, energy, radius | niche light + motes |
| `gate` | span, height | two post collisions only, so the path stays open |
| `rune_stone` | height, color, seed | glyph light |
| `ring_stones` | r, angles [deg] | rune stones on an ellipse |
| `dais` | | crystal lights + motes |
| `campfire` | seats [[dx,dy,len]] | fire particles, light, seat logs |
| `log`, `stump`, `pillar`, `signpost`, `rock` | length/radius, r, moss, walk | collision (rock `walk: true` skips it) |
| `bridge` | span, width | `bridge` layer; open the water with `water.crossings` |
| `figure` | cloak, staff | placeholder party member |
| `light` | light, color, energy, radius, z | a bare light |

## Godot layers (draw order)
ground, shade, plateau (y-sorted, under the cliff face), water, fall, bridge, ysort, canopy, fg. Then CanvasLayer 1 (fog, haze, rays, glow particles, halos) and layer 5 (post grade).
