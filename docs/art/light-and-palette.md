# Light and palette (art bible, chapter 1)

The light chapter of the future art bible: what the concept art's light measures, the light rig chosen from it, and how the renderer
presets switch it. Delivery plan items B1 and B2. Owner of the values: `src/OpenBike.Core/World/LightRig.cs` (time of day),
`src/OpenBike.Core/World/GraphicsPreset.cs` (Low/Medium/High/Ultra), `src/OpenBike.Core/World/ColorGrade.cs` (the grade),
`game/style/GameStyle.tres` (effect tuning that does not change with the settings) and `game/style/shaders/sky.gdshader` (the sky).
`game/scripts/world/RideLook.cs` applies them to a ride.

## 1. How it was measured

`tools/art/sample_concepts.py <folder>` (PIL and numpy). For every image it drops the bottom 22 % (the rider's arms and bars), sorts the
remaining pixels into classes by hue, saturation, value and height in the frame, and reports each class's median colour plus the
median of its brightest quarter ("sunlit") and darkest quarter ("shade"):

| class | rule |
|---|---|
| sky zenith | blue (hue 185-240), saturation > 0.25, in the top 8 % of the frame |
| sky horizon | the same blue pixels in the lowest tenth of the sky, just above the skyline |
| cloud | saturation < 0.12, value > 0.8, top 30 % |
| foliage | hue 55-150, saturation > 0.3 |
| road | saturation < 0.2, value 0.12-0.75, below 58 % of the height |
| stone | hue 25-55, saturation 0.08-0.45, value > 0.35 (Portland stone, stucco) |
| brick | red-orange, saturation 0.4-0.85 |
| highlight | the brightest 0.5 % of the frame |

The same script runs on our own captures, so the target and the result are measured the same way.

## 2. The concept images (all 18)

Sunlit / shade pairs, sRGB hex.

| image | sky zenith | sky horizon | cloud | foliage | road | stone | brick | highlight | mean luma | mean sat |
|---|---|---|---|---|---|---|---|---|---|---|
| Acton High Street | #549cf6 | #7898ca | #f6ecf1 | #c2ca26 / #35470f | #8e808f / #746671 | #fcecda / #a89073 | #bd6e58 / #633229 | #fefcf7 | 0.57 | 0.37 |
| All Souls Church | #62a3f5 | #9dd1fd | #f0f2fd | #99a20a / #2d3a0d | #aa9e9f / #343239 | #fce0ba / #b4906f | #9a6c50 / #603d25 | #faf9fe | 0.64 | 0.42 |
| Apsley Gate | #65a9fc | #92cdfa | #e2eefd | #a7bc21 / #2e4c1e | #8b7a81 / #565052 | #f9d4b0 / #9d8165 | #b5866a / #5e3f2f | #f5f0f1 | 0.56 | 0.38 |
| Baker Street | #b7ddfe | #7086a7 | #e5eee9 | #c6bf2c / #555917 | #9a8b93 / #3c393c | #f9e7ce / #877656 | #a86b49 / #663d29 | #fdfdfc | 0.55 | 0.44 |
| Buckingham Palace | #63a4f1 | #94c9fd | #e3dce7 | #99af22 / #3a5619 | #968589 / #231f22 | #fbd9b3 / #b99574 | #af6868 / #94555b | #fcf0ea | 0.55 | 0.43 |
| Canary Wharf | #388ccb | #5a99b5 | #f7f6ea | #faf69c / #45512d | #949192 / #454542 | #fcecb6 / #776751 | - | #fefefe | 0.54 | 0.42 |
| Constitution Hill | #61a8fd | #98d0fd | #fcf8e3 | #9fb71d / #304d18 | #a89996 / #3d393c | #fee9cf / #b7967c | #c88176 / #66302d | #fef7dc | 0.50 | 0.49 |
| Horse Guards Parade | #66a2f4 | #afd4fd | #eaeafb | #9bab30 / #313b1f | #90848f / #312c2e | #fcdfbc / #c6a280 | #ac7b5e / #6f4a38 | #fbf4fa | 0.61 | 0.33 |
| Hyde Park Barracks | #8fafe7 | #92a7c6 | #e0d9e6 | #989f2b / #324513 | #a19399 / #302e31 | #ebc6a1 / #93775f | #bf6345 / #6d3a2d | #fef7f0 | 0.51 | 0.40 |
| Notting Hill Gate | #546c8d | #526d8e | #e7ebf9 | #9bb43a / #324712 | #a3999b / #434042 | #f8e4d2 / #897a65 | #a25a45 / #522628 | #fcfcfe | 0.60 | 0.18 |
| Oxford Street | #58a1fd | #9cd1fd | #eae6e3 | #c5db20 / #384908 | #968a8f / #2c292e | #feead6 / #927d62 | #b66c53 / #653831 | #faf4f2 | 0.54 | 0.35 |
| Park Cresent | #abc5fb | #b8d3fd | #e9e6f4 | #9ea32e / #39471c | #8f797a / #29252a | #fce3c7 / #c1a084 | #b17d64 / #704134 | #f8f0f3 | 0.51 | 0.29 |
| Regent Street | #519bf4 | #91c8fd | #e4e1dc | #b8b713 / #384504 | #8a828a / #2b282b | #fde8d2 / #b59a82 | #8a634b / #593024 | #fcf2e2 | 0.60 | 0.32 |
| Tower Bridge | - | #658bb6 | #dde1f4 | #a0b92e / #3a5523 | #ac9ea0 / #635c63 | #f4d2b4 / #88745f | #ab5f4e / #432f25 | #faf9fe | 0.62 | 0.26 |
| Trafalgar Square | #59a6fd | #87c7fd | #e0dbdc | #aeb914 / #415402 | #9b8a97 / #63585d | #fce4c9 / #c3a180 | #a47057 / #522e1a | #fbf2e3 | 0.57 | 0.43 |
| Wellington Arch | #55a9f9 | #97cdfc | #e4d2e0 | #a2a714 / #334e18 | #806d7b / #5c5768 | #feedbd / #816b51 | #c38966 / #9a684c | #fef5c3 | 0.51 | 0.55 |
| Westminster | #63a5fc | #96c6fc | #e6dfdf | #9cae19 / #2f4d18 | #958486 / #3d383e | #fde8d2 / #9f8468 | #b07157 / #99282f | #feeedb | 0.55 | 0.42 |
| Whitehall Cenotaph | #8ac0fd | #b0d8fd | #f3ebe1 | #a0aa1c / #36481a | #a99d9d / #505061 | #fdead8 / #a68a6d | #b48466 / #7f5341 | #fdf5ea | 0.57 | 0.36 |

Medians over the 18 images, and what they say:

| class | median | sunlit | shade | sunlit / shade (linear R, G, B) |
|---|---|---|---|---|
| sky zenith | #62a5f9 | #74b3fc | #5ba2f2 | |
| sky horizon | #93c8fc | | | |
| cloud | #e6e8e8 | #faf3f4 | #d2cfde | 1.47, 1.44, 1.24 |
| foliage | #526e1c | #a0b622 | #364a18 | 9.7, 6.7, 1.7 |
| road | #746a72 | #968a90 | #3d393d | 6.6, 6.2, 6.0 |
| stone | #eeccaa | #fce6c8 | #a2876a | 2.7, 3.3, 4.0 |
| brick | #915341 | #b06e57 | #663a2d | 3.3, 3.7, 3.6 |
| highlight | #fcf5f2 | | | |

Frame: mean luma 0.556, mean saturation 0.387, contrast (luma p95 - p5) 0.658.

- **Sky.** A saturated azure (hue 213, saturation 0.61) at the top of the frame, about 20 degrees up, fading to a lighter, less saturated
  blue (#93c8fc) at the skyline. Not a warm sunset sky: the warmth is in the light and a band near the sun, not in the whole sky.
- **Key to fill.** On the road, a near-neutral surface, sunlit is 6 times shade in linear light, nearly the same in every channel (red a
  touch higher). With the sun near 28 degrees (sin = 0.47) that is a sun about 11 times the sky fill on a level surface: strong, crisp
  shadows. The shade is only slightly cooler than the light, so the fill must be a desaturated sky, not a saturated blue.
- **Warm light.** Sunlit stone is a warm cream (#fce6c8) and highlights are warm white (#fcf5f2): a warm but not orange sun.
- **Foliage** catches the sun as a saturated yellow-green (#a0b622) over a deep olive shade: the strongest sunlit/shade ratio in the set.
- **Clouds** are near-white facets (#faf3f4) with lavender-grey shaded facets (#d2cfde).

## 3. The light rig

### Golden hour (the default)

| | value | from |
|---|---|---|
| Sun | 28 degrees up at azimuth 240 (WSW), colour #ffd8b0 (about 4200 K), energy 4.0 | 20-35 degrees in the brief; the 0.10.0 sun's WSW azimuth kept; warm cream on stone; M12 took it from #ffdcb0 (about 4300 K; too orange under the 1.25 saturation boost) to #ffe6d0 (5000 K), which left golden hour the coolest rig, and the 0.17 fix to #ffd8b0, a shade warmer than 0.16's, under the lower saturation (section 6). Kelvin by McCamy's formula on the sRGB colour |
| Fill | sky light (ambient source Sky), energy 0.6; the radiance pass sees the sky 75 % desaturated | near-neutral shade on the road |
| Sky | zenith #1a62d8, horizon #86c4fb, warm band under the sun #ffd4a3; gradient power 0.55 | after AgX these land at #55a5ec / #7ab8e2 in frame (concept #62a5f9 / #93c8fc) |
| Sun disc | radius 0.022 rad, energy 30 (HDR, blooms), halo 0.5 with falloff 14 | glow on the sun |
| Clouds | 60 % cover; lit #fff3ea, shade #c9c3dc; Voronoi facets 10 per dome unit; 3D clouds (SkyLife) tinted #fff3ea | cloud classes |
| Haze | depth fog #e6d0b4 (0.17 fix; #d9d4cf before) from 80 m to 2400 m, 0.6 at the end; aerial perspective 0.3; sun scatter 0.08 | warm distance haze |
| Air | volumetric fog 0.0003 /m (0.0006 to 0.16), albedo #ffdcb4 (`LightRig.AirAlbedo`, 0.17 fix; GameStyle's #fff7eb in the other rigs), anisotropy 0.7, ambient inject 0.05, 200 m long; the sun scatters into it at 2x its energy | a golden glow toward the sun and through the canopies, no milky foreground |
| Shadows | PSSM 4 splits (7 %, 20 %, 45 %), blend, blur 1.5, soft filter per preset | long, soft-edged shadows |
| Contact | SSAO radius 1.6, intensity 1.6, power 1.6, light affect 0.2; SSIL radius 4, intensity 0.9 | contact shadowing and bounce |
| Glow | screen blend, intensity 0.7, strength 1.1, threshold 1.4, HDR scale 2, bloom 0.04 | the sun and lit gilding bloom; pale stone mostly does not |
| Tonemap | AgX, exposure 1.1, AgX contrast 1.3; adjustment contrast 1.1, saturation 1.1 (`LightRig.Saturation`; GameStyle's 1.25 in the other rigs) | frame luma, saturation and contrast |
| Grade | 32^3 LUT from `ColorGrade.Concept`: shadows +(-0.025, 0, +0.045), highlights +(0.035, 0.012, -0.03), vibrance 0.3, S-curve 0.18 | cool shade, warm highlights |

### Midday

Sun 58 degrees at 200, #fff6ea, energy 2.4; fill 0.7; zenith #1554c8, horizon #9ccdf8; clouds 50 %; haze from 120 m to 2600 m;
volumetric 0.0004; exposure 1.0. The 0.10.0 look, cleaned up.

### Overcast

Sun 40 degrees at 220, #e4e8ee, energy 0.9, shadow opacity 0.35, no sun disc; fill 1.6; grey sky #8a98ab to #c4cad2; clouds 95 %;
haze from 60 m to 1800 m, 0.8; volumetric 0.002; exposure 1.25.

## 4. Result against the target

The ten concept viewpoints (`openbike-research/evidence/visual-gap-2026-12-06/notes.md` cameras) measured with the same script:

| | concept (18) | 0.10.0 Mobile (10) | this rig, High (10) |
|---|---|---|---|
| sky zenith | #62a5f9 | #319af0 | #52a4ec |
| sky horizon | #93c8fc | #7bc0f3 | #7cb8e0 |
| cloud | #e6e8e8 | #e1e2ea | #e0d6cc |
| foliage sunlit / shade | #a0b622 / #364a18 | #8ab256 / #3b602c | #c2c448 / #3a4c17 |
| road sunlit / shade | #968a90 / #3d393d | #a4aa9d / #595f6a | #7d7272 / #504e54 |
| stone sunlit / shade | #fce6c8 / #a2876a | #ded5c6 / #9e9080 | #f0dac0 / #93806a |
| mean luma | 0.556 | 0.533 | 0.558 |
| mean saturation | 0.387 | 0.411 | 0.440 |
| contrast p95 - p5 | 0.658 | 0.529 | 0.674 |

The sky, the stone, the frame's brightness and contrast now sit on the concept's numbers; the grade measurably cools the shade and warms
the highlights (Trafalgar Square with and without the LUT: shadows R -7, B +3; highlights B -5, in 0-255). Saturation runs a little
over the concept's because the golden light warms everything; the warm cast is the brief's.

What the light cannot fix and belongs to the surface work (B3): our road albedo is a dark blue-grey, so roads in shade read navy where
the concept's are a mauve grey or red tarmac; the plazas' near-white albedo clips under a golden sun where the concept has jointed
flags; foliage colours come from the tree models (M7).

## 5. Graphics presets

The Graphics setting (settings.json `WorldDetail`; with none saved, Ultra on a discrete GPU and Medium otherwise, `GraphicsPreset.DefaultSetting`) sets world life (WorldDetailLevel) and the renderer (GraphicsPreset):

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| renderer | Mobile | Forward+ | Forward+ | Forward+ |
| SSAO | off | low, half size | medium | ultra |
| SSIL | off | off | low, half size | ultra |
| glow | off | on | on | on |
| volumetric fog (shafts) | off | off | on | on |
| sun shadows | 120 m, 2 splits, very low soft filter, 2048 atlas | 200 m, 4 splits, low, 4096 | 280 m, 4 splits, medium, 4096 | 500 m, 4 splits, ultra, 8192 |
| anti-aliasing | FXAA | MSAA 2x | MSAA 4x | MSAA 8x |
| mesh LOD threshold | 2 px | 1.5 px | 1 px | 0.25 px |
| verge bushes | 50 % | 75 % | 100 % | 100 % |
| world life | Low | Medium | High | High, more clouds |

Ultra was raised in 1.4 (graphics before frame rate). Tried there and left out, judged from screenshots at six fixed spots: SDFGI
darkened the shaded walls to a muddy brown against the golden-hour pastels; SSR showed no visible reflection on the Thames or the
Canary Wharf glass (their shaders paint their own); TAA softened the facets and ghosted the London Eye's spokes, so MSAA 8x replaced it.

**Switching renderer.** Godot picks the renderer at start-up. `project.godot` says Forward+. When the saved preset wants the other
renderer (Low wants Mobile), the game relaunches itself once at start-up with Godot's own `--rendering-method mobile` and quits, before
touching any device, ride file or upload (`App.RelaunchForRenderer`, rule in `RendererSwitch`). It passes the process's whole command
line (Godot hides the engine flags it consumed), with a relative `--path` made absolute. Any explicit `--rendering-method` on the command
line wins and is never relaunched, so the relaunch cannot loop; a fallback renderer (gl_compatibility, no Vulkan or D3D12) is never
switched. The settings card says "Restart OpenBike to switch renderer" when the choice needs it. The state lives only in settings.json,
so a dev run with a scratch `--settings-path` never changes the owner's set-up.

Dev flags: `--rendering-method mobile|forward_plus` (Godot's, before `--`) forces a renderer; `--look-tweak "env.<property>=<number>;
sky.<uniform>=<number or #hex>;sun.<property>=<number>;env.lut=0"` overrides look values for one run without a rebuild.

## 6. The low-sun pass (M12, 0.17.0)

The 0.15 review found three golden-hour faults that were the light's, not the materials': the Hyde Park Barracks' dark red-brown brick
(vertex colour #6f3f35) rendered orange in sun (#e06533), the Landseer lions' near-neutral bronze (#59504e) a saturated brown on the sunlit
flank (#7d5936, the concept's sunlit bronze #615453), and Marble Arch, backlit 120 m down Oxford Street, a pale block with no form.
Probed with `--look-tweak` and measured in fixed boxes (sRGB median, HSV saturation) and over ten eye-level viewpoints with
`tools/art/sample_concepts.py` (evidence: `openbike-research/evidence/wave-f/m12-finish/look`):

- **The sun's colour** carried most of it. With a white sun the lion's flank measures saturation 0.14, the concept's; with the grade and
  the saturation boost off it still measures 0.38 under #ffdcb0. A sun 28 degrees up is about 5000 K, not 4300 K: #ffe6d0.
- **The saturation boost** (adjustment 1.25) compounds a warm light on warm surfaces; golden hour now takes 1.1. Frame mean saturation
  over the ten views: 0.446 before, 0.390 after (the concept's 0.387).
- **The air**: the volumetric fog's forward scatter toward the low sun lifted the arch's shaded east face to the haze's level (arch
  #c7af94 against the haze #dac7b9); half the density leaves a darker, legible arch (#ab9f96) and the glow toward the sun.

| | before (0.16) | after |
|---|---|---|
| barracks brick, sunlit pier | #e06533 (saturation 0.77) | #d66d4b (0.65) |
| Trafalgar lion, sunlit flank | #7d5936 (0.57) | #775f4c (0.36) |
| Marble Arch / the haze behind it | #c7af94 / #dac7b9 | #ab9f96 / #d7c7ba |
| ten views: stone sunlit / highlight | #ecdac8 / #fff2d7 | #eedccd / #fef4e0 (concept #fce6c8 / #fcf5f2) |
| ten views: mean luma, saturation, contrast | 0.490, 0.446, 0.690 | 0.484, 0.390, 0.70 (concept 0.556, 0.387, 0.658) |

The brick keeps much of its saturation under any light (0.57 under a white sun): the rest is its vertex colour's, which this pass does
not touch. Midday and Overcast are unchanged (their own sun colours, density and the 1.25 boost).

**0.17 fix: the warmth back.** The pass above left golden hour the coolest light: frame warmth (mean R - B over 352 golden-hour stills) fell
from +0.028 at 0.16 to +0.002, below Midday's and Overcast's, with lilac-grey roads and a grey haze toward the sun. The sun's colour, the
lower saturation and half the air together did it. Under the lower saturation a warm sun no longer browns the bronze or the brick as far as
0.16's, so the sun goes to #ffd8b0 (about 4200 K, a shade warmer than 0.16's #ffdcb0) with the saturation kept at 1.1 and the density at
0.0003, the depth haze turns amber-cream (#d9d4cf to #e6d0b4) and the near air scatters warm (volumetric albedo #ffdcb4,
`LightRig.AirAlbedo`; GameStyle's #fff7eb stays in the other rigs). The haze colour alone moved nothing measurable (the depth fog barely
reaches eye-level views); the sun carried most of it and the warm air the glow toward the sun. Tuned over a fixed 37-still subset that
tracks the full set, then measured over all 352 (evidence: `openbike-research/evidence/0.17/fix/look` and `fix/r2/look`):

| | 0.16 | 0.17 (M12) | 0.17 fix |
|---|---|---|---|
| 37 stills: warmth, saturation, luma | +0.019, 0.397, 0.561 | -0.009, 0.342, 0.559 | +0.018, 0.374, 0.552 |
| 352 stills: warmth, saturation, luma | +0.028, 0.410, 0.523 | +0.002, 0.357, 0.522 | +0.025, 0.386, 0.514 |
| Trafalgar lion, sunlit flank | #7d5936 (0.57) | #6b5747 (0.34) | #6c4e37 (0.49) |
| barracks brick, sunlit | #e06533 (0.77) | #d86f4c (0.65) | #d8683c (0.72) |
| Outer Circle haze toward the sun / road | #e8cba2 / #a38577 | #cbb69d / #9e8a88 | #cfa57c / #a08479 |

The 0.16 lion and brick are the boxes of the table above; the others are boxes on this round's lion and barracks views (its M12 lion box
reads a little darker than the one above, the brick the same). Over the 22 preset positions golden hour is again the warmest light (+0.069
against Midday's +0.041 and Overcast's +0.067; 0.16 +0.079, M12 +0.050), and the rider does not glow under the warmer sun: the sunlit jersey
#fe9243 (luma 0.64), in shade #a64007 (0.32), as under #ffe6d0 (art bible, the rider).
