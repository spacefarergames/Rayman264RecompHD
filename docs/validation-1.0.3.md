# 1.0.3 validation

Native Windows Direct3D 12 runs on AMD Radeon (TM) Graphics, driver 31.0.21927.4000, using the bundled 1,163-entry pack. Scripted runs cover the Woods introduction and gameplay, walking/jumping, camera rotation, HD model off/on, and loading Fairy Glade. Renderer exports were inspected for model visibility, textures and fog composition. Both Auto Compatibility and Full effects paths were exercised. These are bounded smoke tests, not a complete playthrough or a test of every animation/GPU. Audio was muted through SDL’s dummy driver for these graphics runs; they are not listening tests.

Regression checks:

- Concurrent camera publication; coherent snapshots during contention.
- Scene/modelview interpolation, aspect correction and relative lighting.
- Vegetation ordering before HUD/sprites and primary depth ownership.
- Reviewed material masks, stable vegetation roots and GPU compatibility policy.
- Actor combiner: textured RGB, opacity independent of fog alpha, two-cycle combined-result passthrough and single-cycle variant.
- 31 texture worker checks, including soft alpha and prebuilt pack retention.
- Ten model checks for normalized deformation bindings, native translation, UV identity, local PNGs, stable vertex loads, quantized bounds and limb axes.
- Full/Compatibility shader variants compiled to DXIL and SPIR-V (eight combinations).

Unknown native model variants keep the original rendering. Report any bad expression or animation with its level and action. Source and prepared model assets are included with attribution so the adapter can be refined.

The public ROM-free executable was tested with Z64, V64, N64 and a ZIP with a Unicode filename. Each imported through the same validator, stored the expected normalized image under the managed data root, preserved an existing graphics value, and quit normally. Invalid input and an ambiguous two-ROM ZIP returned code 2 without changing the stored image. Ordinary menu startup with no flags was exercised and closed cleanly. Partial JSON settings use schema defaults before custom parsers run. Managed RT64 data is routed to cache/rt64. The public build also rendered the planar-shadow demonstration with native capture; grass and screen-space contact shadows were disabled for that image so the planar silhouette is visible.

The Windows payload also includes the unmodified x64 Microsoft C++ app-local release runtime. Packaging rejects inputs missing the directly imported CRT DLLs. The source runtime comes from Visual Studio’s redistributable tree; no debug runtimes or system-folder copies are used.

Additional native face run: both hair pieces render yellow; original eye material/UV transitions are observed during Woods/Fairy Glade actions. Eye/mouth deformation scales to the HD feature bounds while preserving common translation. Ten model checks include wrapped hair colors and facial scale/translation. A subsequent WASAPI run without frame dumps reduced sampled HD-model CPU cost from roughly 24–28 ms to 0.8–1.8 ms after removing a per-vertex environment lookup. This is telemetry, not a listening test.

The 65-second scripted WASAPI test completed with no logged audio-underrun recovery. Sampled HD actor cost was 0.758–1.856 ms. Sampling does not guarantee a stutter-free full playthrough.

The HD eye mapping insets the native texture’s outer skin border so it does not wrap around the eye globe as a side lid. The original vertical UV orientation, horizontal blink seam and animated material changes are retained. Native close-up captures verify open and closed eyes; no UV rotation is applied.
