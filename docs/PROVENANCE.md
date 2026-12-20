# Provenance and independence review

This is a living evidence record, not a certificate of originality or a legal opinion.
[Kodali Roshan](https://github.com/KODALIROSHAN2006) maintains the project. The source and
artwork changes below were developed with AI assistance. The history and published v1.0
release are retained as historical records.

## Baseline

- Audited `main` at `a6e7a5467cb10049e6b11d4c1be00d5f78bdb1e3`
  (204 tracked files) and v1.0 at `eb92ee99c5bd96097b5e1b71a9d513e57a296a13`
  (186 files), against [the credited WPF v1.28.0 reference](https://github.com/mihailkotovski/DynamicIsland/tree/v1.28.0)
  at `5f48c79dc971b8b525c3fc276411a9aae2f0ee3a`.
- Exact-file comparison identified three copies of the upstream earbud sheet and no
  other identical tracked files in the compared snapshot. SHA-256 of the common sheet:
  `4a97aa04aeb6f8c1bb66de0adf4127e5752c972acdd68d138c82a07e8a544b55`.
  It was also extracted and matched from the checksum-verified v1.0 EXE.
- Targeted source reading found a distinctive mix of shared animation constants, frame
  blending, easing and shake sequences. The native lyrics implementations shared provider
  selection and request details with the upstream catalogue. Exact-file comparison alone
  cannot detect either kind of similarity or determine legal status.

## Replacements in current source

| Area | What changed | Evidence |
| --- | --- | --- |
| Windows earbud connection | Removed sprite-based drawing and old motion in both native paths. The replacement is a code-drawn pair with staggered movement and a reduced-motion state; known and unknown battery levels remain distinct. | [Motion model](../island/core/earbud_notice.py), [Qt renderer](../island/ui/earbuds.py), [render tests](../tests/test_earbud_notice.py). |
| Web connection cue | Removed public sprite and old frame loop. Inline SVG uses independent paths and CSS with reduced-motion handling. | [SVG component](../src/components/EarbudsAnimation.tsx), [style](../src/components/EarbudsAnimation.css). |
| Device, weather and app art | Replaced bitmap status artwork and the app mark with project-authored shapes, gradients and paths. No model or external reference image was included in the generation inputs. Removed an unreferenced web screenshot. | [Artwork generator](../tools/draw_project_art.py), [asset directory](../assets). |
| Desktop synchronized lyrics | Replaced the catalogue request choreography with an implementation of LRCLIB's documented lookup. Removed undocumented providers. Media controls and time-synchronized display still work; coverage is now limited to tracks available through LRCLIB. | [Provider adapter](../island/services/lyrics.py), [adapter tests](../tests/test_pure_services.py). |
| Distribution | Kept third-party notices, added an inventory and blocked public package generation until concrete obligations are verified. Development runs are unaffected. | [Inventory](THIRD-PARTY-INVENTORY.md), [distribution tests](../tests/test_distribution_provenance.py). |

## Still open

- This comparison is not a file-by-file human determination of authorship or a comparison
  against all other projects. Review remaining cross-language and layout similarities,
  generated visual artifacts and historical reference snapshots before declaring the project
  fully independent.
- Document verified rights per dependency and shipped binary, and validate Qt obligations
  before publishing a new Windows binary. MIT does not cover the project's third-party
  dependencies, service data or historical reused assets.
- Verify hardware and operating-system behavior on Windows. Offscreen rendering and
  automated tests do not validate an actual Bluetooth transition, sign-in startup,
  per-app audio or physical monitor combinations.
