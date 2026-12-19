# Material and actor development validation

These checks cover development changes after published 1.0.3. They do not replace that download.

- Six C++ renderer checks passed, including retained triangles in mixed actor batches and sprite ranges after inserted draws.
- 31 texture worker tests, 11 Rayman preparation tests, six additional actor tests and two HD pack installation/resume tests passed.
- DirectX/Vulkan shader checks passed for the regular and compatibility paths, with and without pixel AA. Runtime patch reproduction left all 58 patched files unchanged. RecompLauncher schema validation passed.
- Four prepared NPC assets reproduced byte-for-byte from their attributed source GLBs and versioned binding metadata.
- The scripted native guard/Ly sequence exited successfully. Guard replacements stabilized at 30 parts in the two-guard shot; Ly's native head/tail bounds fit the corrected association envelope. Razorbeard uses only the HD hat; his remaining parts stay native.
- An independent comparison verified exact 2× width/height and restored alpha for all 2403 existing HD PNGs. The rebuilt RTZ matched all 1167 active files byte-for-byte. Original pack files remain backed up.
- An 80-second WASAPI run with the doubled pack and effects enabled exited successfully, with 0 logged audio-underrun recoveries. Sampled scene GPU time ranged from 0.741 to 8.484 ms. No frame dump or Upscayl inference ran during this timing sample.

This is a bounded scripted test on one GPU. It does not establish performance or flawless animation across every level, dialogue or unsupported GPU. Compatibility shaders compile successfully; additional hardware was not available for a native run. Water uses an approximate environment response, and NPC facial retargeting remains limited with native fallbacks.
