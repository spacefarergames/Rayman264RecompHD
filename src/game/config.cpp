// The settings: RecompFrontend's General, Controls, Graphics, Sound and Mods tabs, with its default bindings. Its own
// Graphics options carry what a recomp needs: Resolution and MS Anti-Aliasing (high resolution), Framerate
// (interpolation to the display's rate) and Aspect Ratio and HUD Placement (widescreen). The General tab adds Mouse
// Sensitivity, mouse look (src/game/mouse_look.cpp): 50% on a new profile, so a new profile's mouse look is on, where
// RecompFrontend's own option starts at 0 and speaks of Zelda's items, so the tab leaves its own out and adds this one.
// At 0 the camera is the console's and the cursor isn't held in the window. It leaves out Rumble Strength and Gyro
// Sensitivity: the game has no Rumble Pak support (no osMotor in its code, no "Rumble Pak" in its ROM) and nothing in
// it reads the gyro, so each would change nothing.

#include <filesystem>

#include "recompui/config.h"
#include "util/file.h"
#include "rayman2.h"
#include "common/rt64_hd_effects.h"
#include "common/rt64_hd_collectibles.h"

static void apply_hd_options() {
    auto& config = recompui::config::get_graphics_config();
    RT64::HD::lumModels = std::get<bool>(config.get_option_value("hd_lum_models"));
    RT64::HD::collectibleRange = std::get<uint32_t>(config.get_option_value("hd_collectible_distance"));
    RT64::HD::planarShadows = std::get<bool>(config.get_option_value("hd_planar_shadows"));
    RT64::HD::planarWorld = std::get<bool>(config.get_option_value("hd_planar_world"));
    RT64::HD::planarStrength = float(std::get<double>(config.get_option_value("hd_planar_strength"))) / 100.0f;
    RT64::HD::planarSoftness = float(std::get<double>(config.get_option_value("hd_planar_softness"))) / 100.0f;
    RT64::HD::globoxModel = std::get<bool>(config.get_option_value("hd_globox_model"));
    RT64::HD::henchmanModel = false; // Temporarily disabled in 1.0.4, including existing profiles.
    RT64::HD::razorbeardModel = std::get<bool>(config.get_option_value("hd_razorbeard_model"));
    RT64::HD::lyModel = std::get<bool>(config.get_option_value("hd_ly_model"));
    RT64::HD::raymanModel = std::get<bool>(config.get_option_value("hd_rayman_model"));
    RT64::HD::bloom = float(std::get<double>(config.get_option_value("hd_bloom"))) / 100.0f;
    RT64::HD::lighting = float(std::get<double>(config.get_option_value("hd_lighting"))) / 100.0f;
    RT64::HD::shadows = float(std::get<double>(config.get_option_value("hd_shadows"))) / 100.0f;
    RT64::HD::capture = std::get<bool>(config.get_option_value("hd_capture"));
    RT64::HD::capture2D = std::get<bool>(config.get_option_value("hd_capture_2d"));
    RT64::HD::ao = float(std::get<double>(config.get_option_value("hd_ao"))) / 100.0f;
    RT64::HD::compatibilityMode = std::get<uint32_t>(config.get_option_value("hd_compatibility"));
    RT64::HD::effectQuality = std::get<uint32_t>(config.get_option_value("hd_effect_quality"));
    RT64::HD::leaves = std::get<bool>(config.get_option_value("hd_leaves"));
    RT64::HD::leafDensity = float(std::get<double>(config.get_option_value("hd_leaf_density"))) / 100.0f;
    RT64::HD::water = std::get<bool>(config.get_option_value("hd_water"));
    RT64::HD::waterReactive = std::get<bool>(config.get_option_value("hd_water_reactive"));
    RT64::HD::normalMaps = std::get<bool>(config.get_option_value("hd_normal_maps"));
    RT64::HD::normalStrength = float(std::get<double>(config.get_option_value("hd_normal_strength"))) / 100.0f;
    RT64::HD::surfaceShine = float(std::get<double>(config.get_option_value("hd_surface_shine"))) / 100.0f;
    RT64::HD::textureRelief = float(std::get<double>(config.get_option_value("hd_texture_relief"))) / 100.0f;
    RT64::HD::waterMotion = float(std::get<double>(config.get_option_value("hd_water_motion"))) / 100.0f;
    RT64::HD::waterStrength = float(std::get<double>(config.get_option_value("hd_water_strength"))) / 100.0f;
    RT64::HD::framebuffers = std::get<bool>(config.get_option_value("hd_framebuffers"));
    RT64::HD::grass = std::get<bool>(config.get_option_value("hd_grass"));
    RT64::HD::particles = std::get<bool>(config.get_option_value("hd_particles"));
    RT64::HD::grassDensity = float(std::get<double>(config.get_option_value("hd_grass_density"))) / 100.0f;
    RT64::HD::particleDensity = float(std::get<double>(config.get_option_value("hd_particle_density"))) / 100.0f;
    RT64::HD::textures = std::get<bool>(config.get_option_value("hd_textures"));
}

// UI controls read the temporary values while the Apply/Cancel footer is open.
// Each compound condition is evaluated once; independent parent dependencies
// would otherwise overwrite each other's disabled state in the frontend.
static void update_hd_controls() {
    auto& config=recompui::config::get_graphics_config();
    auto on=[&](const char* id){return std::get<bool>(config.get_temp_option_value(id));};
    auto disabled=[&](const char* id,bool value){config.update_option_disabled(id,value);};
    const bool maps=on("hd_normal_maps")&&on("hd_textures");
    disabled("hd_normal_maps",!on("hd_textures"));
    disabled("hd_normal_strength",!maps);disabled("hd_surface_shine",!maps);
    for(const auto& pair:std::vector<std::pair<const char*,const char*>>{
        {"hd_water_motion","hd_water"},{"hd_water_strength","hd_water"},{"hd_water_reactive","hd_water"},
        {"hd_grass_density","hd_grass"},{"hd_leaf_density","hd_leaves"},{"hd_particle_density","hd_particles"},
        {"hd_planar_world","hd_planar_shadows"},{"hd_planar_strength","hd_planar_shadows"},{"hd_planar_softness","hd_planar_shadows"},
        {"hd_capture_2d","hd_capture"}})disabled(pair.first,!on(pair.second));
    disabled("hd_henchman_model",true);
}

void r2::init_config() {
    std::filesystem::path app_dir = recompui::file::get_app_folder_path();
    if (!app_dir.empty()) {
        std::filesystem::create_directories(app_dir);
    }

    recompui::config::GeneralTabOptions general_options{};
    general_options.has_rumble_strength = false;
    recomp::config::Config& general = recompui::config::create_general_tab(general_options);
    general.add_percent_number_option(
        recompui::config::general::options::mouse_sensitivity,
        "Mouse Sensitivity",
        "Turns the camera with the mouse while a level plays: left and right swing it around Rayman, as C-Left and "
        "C-Right do, and in first person (C-Up) the mouse looks around, up and down the way the stick does."
        "<br />"
        "<br />"
        "<b>Setting this to zero turns mouse look off, as the game plays on a console.</b>",
        50.0
    );
    recompui::config::create_controls_tab();
    auto& graphics = recompui::config::create_graphics_tab();
    graphics.add_bool_option("hd_lum_models", "Animated 3D Lums", "Use sprite-derived volumetric Lum meshes with the original colours, glow and animation frames. Only world Lums change; HUD icons and collection behaviour stay native.", true);
    const std::vector<recomp::config::ConfigOptionEnumOption> visibility = {{0,"Original","Original"},{1,"Extended","Extended (2x)"},{2,"Far","Far (3x)"}};
    graphics.add_enum_option("hd_collectible_distance", "Object Draw Distance", "Keep loaded Lums, cages and other actors/props visible farther away, with smooth native fades. Original restores console distances. Sector and camera clipping remain active; Far can increase rendering cost.", visibility, uint32_t(1));
    graphics.add_bool_option("hd_globox_model", "HD Globox", "Use the attributed HD replacement with native body-part animation. Unrecognized variants retain the original rendering.", true);
    graphics.add_bool_option("hd_henchman_model", "HD Henchmen (Unavailable)", "Temporarily disabled while the guard replacement is corrected. Guards use their original models.", false);
    graphics.add_bool_option("hd_razorbeard_model", "HD Razorbeard Hat", "Replace only Razorbeard's hat. His original body, face and animation remain unchanged.", true);
    graphics.add_bool_option("hd_ly_model", "HD Ly the Fairy", "Use the attributed HD replacement with native body-part animation. Unrecognized variants retain the original rendering.", true);
    graphics.add_bool_option("hd_rayman_model", "HD Rayman Model", "Use the promo-art Rayman model, following the original game's body-part transforms and vertex deformations. Unrecognized parts keep their original rendering. This changes appearance only; movement, attacks and collision remain the game's own.", true);
    graphics.add_option_change_callback("hd_rayman_model", [](auto,auto,recomp::config::OptionChangeContext context) { if(context==recomp::config::OptionChangeContext::Permanent)apply_hd_options(); });
    graphics.add_bool_option("hd_planar_shadows", "Soft Planar Shadows", "Project animated character silhouettes onto visible ground triangles, with feathered edges and no ray tracing. Recognized native blob shadows are hidden only after a replacement is ready.", true);
    graphics.add_bool_option("hd_planar_world", "Object and Geometry Shadows", "Soft shadows from actors, objects and nearby level surfaces without ray tracing. Quality settings limit the cost.", true);
    graphics.add_percent_number_option("hd_planar_strength", "Planar Shadow Strength", "Darkness of projected ground shadows. Zero disables the pass.", 35.0);
    graphics.add_percent_number_option("hd_planar_softness", "Planar Shadow Softness", "Feather width increases with height above the receiving surface.", 60.0);
    const std::vector<recomp::config::ConfigOptionEnumOption> compatibility = {{0,"Auto","Auto"},{1,"Compatibility","Compatibility"},{2,"Full","Full"}};
    graphics.add_enum_option("hd_compatibility", "GPU Compatibility", "Auto selects a simpler 32-bit post-processing path for integrated/shared-memory and low-memory GPUs. Compatibility keeps lighting, bloom, AO and contact shadows with fixed small sample counts. Full uses the selected effects quality. Restart after changing this to update the framebuffer format.", compatibility, uint32_t(0));
    graphics.add_percent_number_option("hd_lighting", "Dynamic Lighting", "Stable world lighting with a soft player-following fill light, reconstructed from matching scene depth. Zero restores original lighting.", 30.0);
    graphics.add_percent_number_option("hd_bloom", "Bloom", "Soft glow around bright pixels. Set to zero to disable.", 20.0);
    graphics.add_percent_number_option("hd_shadows", "Real-time Contact Shadows", "Depth-based shadows near visible surfaces. Screen-space shadows cannot include objects outside the view. Set to zero to disable.", 35.0);
    graphics.add_percent_number_option("hd_ao", "Ambient Occlusion", "Subtle creases and contact shading using existing depth samples. No additional full-screen pass. Zero disables AO.", 30.0);
    const std::vector<recomp::config::ConfigOptionEnumOption> effects = {{0,"Performance","Performance"},{1,"Balanced","Balanced"},{2,"High","High"}};
    graphics.add_enum_option("hd_effect_quality", "HD Effects Quality", "Balanced reduces bloom and shadow sampling. Performance lowers GPU cost further. High uses more samples.", effects, uint32_t(1));
    graphics.add_bool_option("hd_leaves", "Procedural Leaves", "Add small animated leaf clusters to reviewed leafy side surfaces. Roots follow the native mesh transform.", true);
    graphics.add_percent_number_option("hd_leaf_density", "Leaf Density", "Amount of bounded procedural leaf detail on leafy side surfaces.", 35.0);
    graphics.add_bool_option("hd_normal_maps", "Normal Maps", "Use generated normal maps on opaque 3D surfaces, without ray tracing. Maps load in the background.", true);
    graphics.add_percent_number_option("hd_normal_strength", "Normal Depth", "Strength of the texture's estimated bumps and recesses. Zero keeps the original surface shading.", 25.0);
    graphics.add_percent_number_option("hd_surface_shine", "Surface Shine", "A restrained moving highlight on normal-mapped surfaces. Zero disables the shine.", 12.0);
    graphics.add_percent_number_option("hd_texture_relief", "Level Texture Depth", "Subtle texture-derived surface shading on opaque level meshes. This adds perceived detail without tessellation or ray tracing. Zero restores original materials.", 25.0);
    graphics.add_percent_number_option("hd_water_motion", "Water Motion", "Speed of layered surface ripples. Zero freezes the added ripple motion without changing the game simulation.", 35.0);
    graphics.add_bool_option("hd_water_reactive", "Reactive Water Ripples", "Ripples respond to Rayman at water surfaces. Disable to keep ambient waves only. Works without ray tracing.", true);
    graphics.add_bool_option("hd_water", "Enhanced Water", "Animated ripples, view-angle sky/canopy reflections and soft highlights on reviewed water textures. Lightweight environment approximation; no off-screen object tracing.", true);
    graphics.add_percent_number_option("hd_water_strength", "Water Reflections", "Strength of the water's environment reflection and highlights; the original transparency is preserved.", 35.0);
    graphics.add_bool_option("hd_framebuffers", "HD Framebuffer Images", "Use exact-image HD replacements for stable CPU-drawn 2D screens. Live game, reflection and transition framebuffers remain current at render resolution.", true);
    graphics.add_bool_option("hd_grass", "Reactive Grass", "Generate wind-animated blades on reviewed turf textures and near-horizontal terrain. Grass bends around Rayman and springs back. Distance and geometry budgets limit cost.", true);
    graphics.add_percent_number_option("hd_grass_density", "Grass Density", "Density of procedural grass near the camera; distant blades shrink out smoothly.", 50.0);
    graphics.add_bool_option("hd_particles", "Forest Particles", "Subtle drifting motes above approved grassy terrain, depth-tested against the scene. Disabled in menus and non-grassy areas.", true);
    graphics.add_percent_number_option("hd_particle_density", "Forest Particle Density", "Amount of local floating motes. Low values keep the scene clear.", 35.0);
    graphics.add_bool_option("hd_textures", "HD Textures", "Automatically use generated Upscayl Lite 4x replacements.", true);
    graphics.add_bool_option("hd_capture", "Asynchronous Texture Capture", "Capture texture memory through a bounded background writer. A full queue retries later instead of waiting for disk.", true);
    graphics.add_bool_option("hd_capture_2d", "Capture Text, Logos and 2D Assets", "Include rectangle-drawn fonts, title logo tiles, menu artwork and HUD textures in automatic capture and upscaling. Palette and alpha are preserved.", true);
    const std::vector<recomp::config::ConfigOptionEnumOption> budgets = {
        {0, "AfterPlay", "After play"}, {1, "Background", "Background"}, {2, "Fast", "Fast"}
    };
    graphics.add_enum_option("hd_upscale_budget", "Upscayl GPU Budget", "Background uses small throttled batches so completed textures become visible during play. Fast finishes the queue sooner but competes more with rendering. After play saves GPU work until the game closes. Upscayl Lite is used in every mode.", budgets, uint32_t(1));
    for (const auto* id : {"hd_lum_models", "hd_collectible_distance", "hd_normal_maps", "hd_normal_strength", "hd_surface_shine", "hd_globox_model", "hd_henchman_model", "hd_razorbeard_model", "hd_ly_model", "hd_texture_relief", "hd_water_motion", "hd_planar_shadows", "hd_planar_world", "hd_planar_strength", "hd_planar_softness", "hd_compatibility", "hd_lighting", "hd_bloom", "hd_shadows", "hd_textures", "hd_capture", "hd_capture_2d", "hd_grass", "hd_grass_density", "hd_particles", "hd_particle_density", "hd_ao", "hd_effect_quality", "hd_leaves", "hd_leaf_density", "hd_water", "hd_water_reactive", "hd_water_strength", "hd_framebuffers"}) {
        graphics.add_option_change_callback(id, [](auto, auto, recomp::config::OptionChangeContext context) {
            if (context == recomp::config::OptionChangeContext::Permanent) apply_hd_options();
            update_hd_controls();
        });
    }
    auto& sound = recompui::config::create_sound_tab();
    const std::vector<recomp::config::ConfigOptionEnumOption> latency = {{0,"Low","Low (32 ms)"},{1,"Balanced","Balanced (50 ms)"},{2,"Stable","Stable (80 ms)"}};
    sound.add_enum_option("audio_buffer", "Audio Buffer", "A small reserve helps absorb scheduling spikes. Stable adds latency for machines that still crackle.", latency, uint32_t(2));
    auto applyAudio=[] { auto value=std::get<uint32_t>(recompui::config::get_sound_config().get_option_value("audio_buffer"));RT64::HD::audioBufferMs=value==0?32u:(value==2?80u:50u); };
    sound.add_option_change_callback("audio_buffer", [applyAudio](auto,auto,recomp::config::OptionChangeContext context){if(context==recomp::config::OptionChangeContext::Permanent)applyAudio();});
    recompui::config::create_mods_tab();
    recompui::config::finalize();
    // Existing profiles must not show an unavailable replacement as enabled.
    // Creating later tabs can reallocate the frontend's config vector.
    auto& loaded_graphics=recompui::config::get_graphics_config();
    loaded_graphics.update_option_value("hd_henchman_model",false);
    loaded_graphics.apply_option_value("hd_henchman_model");
    apply_hd_options();
    applyAudio();
    update_hd_controls();
}
