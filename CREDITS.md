# Credits and licenses

### Dynamic Island project
[Read the project’s MIT License](LICENSE.md). It covers the original Dynamic Island Python contributions.

- **Permission:** You may use, modify, and share the project code, including for commercial purposes.
- **Condition:** Keep the copyright and license notice with copies or substantial portions of the code.
- **Warranty:** The software is provided as is, without a warranty.

This is a plain-language summary. The full license text controls.

### Windows libraries and other components
[Read the PyWinRT notice](third_party/PYWINRT-LICENSE.md). It credits the Windows Runtime library used by the app, not the Dynamic Island project itself. Its copyright and license text are reproduced separately.

For Qt, PySide6, and other bundled dependencies, see the [third-party inventory](docs/THIRD-PARTY-INVENTORY.md) and [rebuild notes](docs/REBUILD.md). These components retain their own terms.

## Attribution and distribution notes

This rebuild uses Lucide vector paths from lucide-static 1.91.0. The full ISC and MIT notices are in [LUCIDE-LICENSE.txt](LUCIDE-LICENSE.txt). The icons are bundled locally. No Node runtime is needed.


**Maintainer:** [Kodali Roshan](https://github.com/KODALIROSHAN2006). This Python/PySide project was built with AI-assisted development. The earlier Windows WPF [DynamicIsland 1.28.0 by mihailkotovski](https://github.com/mihailkotovski/DynamicIsland/tree/v1.28.0) was a behavior and visual reference. Mihail Kotovski retains credit for the referenced interaction design. The project is not affiliated with Apple.

The compared upstream tag did not contain a project-wide license file. Its public availability is not a basis for redistributing its code. The upstream WPF executable, C# and XAML and font bundles are not shipped in this tree. An exact-file match cannot detect translated code; see the [provenance record](docs/PROVENANCE.md) for verified changes and areas still under review.

**Historical v1.0 earbud animation.** [AirPods (3rd generation) by polyman](https://sketchfab.com/3d-models/airpods-3e-generation-ed331e742ab944e683dcddd59ab0713e), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The upstream project removed the case and rendered [81 views in Blender](https://github.com/mihailkotovski/DynamicIsland/blob/v1.28.0/Gadgets/Earbuds.png). The earlier public Windows v1.0 release shipped that unchanged sheet; the private v1.0 build in this repository does not use it. The earlier release’s credits document the stated permission; its terms were not independently authenticated in this audit. The asset is excluded from this project's MIT grant. The historical tag and release have not been rewritten.

**Approved connected animation.** [Kodali Roshan](https://github.com/KODALIROSHAN2006) confirmed ownership of the inputs and authorized public distribution of the exact connected animation bundled with this project. The asset is verified by SHA-256 in the Windows build recipe. No personal profile or settings are included.

**Current project artwork.** The connection cues use newly authored Qt paths and an inline SVG on the web, with separate, original motion code. The app mark and weather and device art are generated from [project-authored geometry](tools/draw_project_art.py). These separate vector replacements were made for this project with AI-assisted development. They are distinct from the approved connected GIF above.

The upstream font notes identify Apple’s separate terms. The upstream README credits the AirPods and AirPods Max models to polyman, and the JBL Charge 3 model to Aleksei Rozumnyi, under CC BY 4.0. Those credits describe the reference build. [Apple fonts](https://developer.apple.com/fonts/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Local city suggestions use GeoNames via geonamescache. The Python port indexes the city names and supplies selected English exonyms. Online geocoding and forecasts use Open-Meteo. Location data © GeoNames, CC BY 4.0. Weather data via Open-Meteo, CC BY 4.0. The free hosted endpoint is for noncommercial use. [GeoNames](https://www.geonames.org/) · [Open-Meteo](https://open-meteo.com/en/terms) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The Windows Runtime bindings use [PyWinRT v3.2.1](https://github.com/pywinrt/pywinrt/blob/v3.2.1/LICENSE). Its [MIT notice](third_party/PYWINRT-LICENSE.md) accompanies the executable, installer and portable package.

The Windows application uses Qt Core, Gui, Network, SVG and Widgets via PySide6 and Shiboken. For the open-source build, see [LGPLv3](COPYING-LGPL-3.0.txt), [GPLv3](COPYING-GPL-3.0.txt), [recipient rebuild instructions](docs/REBUILD.md) and the [distribution inventory](docs/THIRD-PARTY-INVENTORY.md). Review of the exact modules and plugins remains open. [Qt licensing](https://www.qt.io/development/open-source-lgpl-obligations)

Lyrics and media artwork belong to their respective rights holders. The native app requests available synchronized lines from [LRCLIB’s documented API](https://lrclib.net/docs), when enabled. No sample songs, recordings, or lyrics catalogue are included.
