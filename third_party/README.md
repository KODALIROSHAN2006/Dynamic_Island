# Embedded third-party notices

Use the executable's `--export-notices` option as described in [REBUILD.md](../docs/REBUILD.md).
The export includes project credits, CPython, PyWinRT, Lucide, GPLv3 and LGPLv3
texts and license files collected from installed wheel metadata.

* [PortAudio](PortAudio.txt) accompanies PyAudioWPatch. The runtime reports
  V19.7.0-devel with unknown revision. This is the [v19.7.0 upstream text](https://github.com/PortAudio/portaudio/blob/v19.7.0/LICENSE.txt).
  The text matches the [attested fork's license](https://github.com/s0d3s/PyAudioWPatch/blob/8b68e78c31dd1e12e9c603901b8cd0d9d6510b2a/portaudio_v19/LICENSE.txt).
  [Windows component notices](PortAudio-components.txt) and the [source index](PortAudio-component-index.json) cover the reviewed Windows sources and header.
  See also [PyAudioWPatch terms](PyAudioWPatch-Apache.txt). The [upstream Windows build log](https://github.com/s0d3s/PyAudioWPatch/actions/runs/37492410232/job/112368245267)
  identifies Cygwin's MinGW-w64 runtime 14.0.0-1 and GCC 14.4.0-1. The wheel also
  contains a GCC 13.4.0 compiler string. See the exact [MinGW-w64 14.0.0 runtime
  notice](MinGW-w64-14.0.0-runtime.txt) and [GCC Runtime Library Exception](GCC-14.4.0-runtime-exception.txt);
  GCC 13.4.0 and 14.4.0 carry byte-identical exception text. The [GPL text](../COPYING-GPL-3.0.txt)
  accompanies that exception. This does not yet identify each statically linked object.
* [PyAudio MIT](PyAudio-MIT.txt) is the original PyAudio project notice, checked
  against the [PyAudio 0.2.14 source distribution](https://pypi.org/project/PyAudio/0.2.14/#files).
* [CC BY 4.0](CC-BY-4.0.txt) covers the GeoNames data. See the attribution and
  local changes in [CREDITS.md](../CREDITS.md). The text comes from [SPDX](https://spdx.org/licenses/CC-BY-4.0.html).
* [Qt attribution index](qt-6.12.1/index.json) maps Qt 6.12.1 source records to
  files named by SHA-256 in the same folder. It includes component names,
  upstream copyright statements where supplied, source paths and license IDs.
  The two archive hashes correspond to the sources linked in the rebuild guide.
  The reviewed scope includes Qt Core, GUI, Widgets, Network, SVG, image formats
  and Qt for Python. It includes some build tools and optional components.
  The Python buffer header contributes its license preamble only.

An attribution entry does not establish inclusion in a particular wheel or grant
permission to redistribute other components. See the [open distribution review](../docs/THIRD-PARTY-INVENTORY.md).
