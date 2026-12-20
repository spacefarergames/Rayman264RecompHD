#include "launcher_support.h"
// Rayman 2: Recompiled on RecompFrontend: its launcher (Load ROM, Start Game), settings menus, input and RT64
// render context. The natives the patches call are recomp_api.cpp, the settings config.cpp, and each input poll hands
// the mouse's motion to mouse_look.cpp.

#include <cstdio>
#include "crash_report.h"
#include "hd_textures.h"
#include "common/rt64_hd_effects.h"
#include <cstring>
#include <cassert>
#include <vector>
#include <array>
#include <string>
#include <stdexcept>
#include <cinttypes>
#include <filesystem>
#include <chrono>

#ifndef __EMSCRIPTEN__
#include "nfd.h" // a browser has no native file dialogs; RecompFrontend asks the page instead
#endif

#include "ultramodern/ultra64.h"
#include "ultramodern/ultramodern.hpp"

#define SDL_MAIN_HANDLED
#ifdef _WIN32
#include "SDL.h"
#else
#include "SDL2/SDL.h"
#include "SDL2/SDL_syswm.h"
#undef None
#undef Status
#undef LockMask
#undef ControlMask
#undef Success
#undef Always
#endif

#include "recompui/recompui.h"
#include "recompui/program_config.h"
#include "recompui/renderer.h"
#include "recompui/config.h"
#include "util/file.h"
#ifdef __EMSCRIPTEN__
#include "audio_output.h"
#endif
#include "recompinput/input_events.h"
#include "recompinput/recompinput.h"
#include "recompinput/profiles.h"

#include "rayman2.h"
#include "librecomp/game.hpp"
#include "librecomp/mods.hpp"
#include "librecomp/helpers.hpp"

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <Windows.h>
#include <shellapi.h>
#include <timeapi.h>
#include "SDL_syswm.h"
#endif

#include "audio_resampler.h"
#include "icon_bytes.h"
#if defined(__linux__)
#include "window_icon_bmp.h"
#endif

const std::string version_string = "1.0.6-dev";

template<typename... Ts>
void exit_error(const char* str, Ts ...args) {
    ((void)fprintf(stderr, str, args), ...);
    assert(false);
    ultramodern::error_handling::quick_exit(__FILE__, __LINE__, __FUNCTION__);
}

ultramodern::gfx_callbacks_t::gfx_data_t create_gfx() {
    SDL_SetHint(SDL_HINT_WINDOWS_DPI_AWARENESS, "permonitorv2");
    SDL_SetHint(SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS, "0");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_PS4_RUMBLE, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_PS5_RUMBLE, "1");
    SDL_SetHint(SDL_HINT_MOUSE_FOCUS_CLICKTHROUGH, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");

    // Emscripten's SDL2 is built without haptics, and asking for them there fails the whole call, gamepads with it.
#ifdef __EMSCRIPTEN__
    const Uint32 sdl_subsystems = SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER | SDL_INIT_JOYSTICK;
#else
    const Uint32 sdl_subsystems = SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER | SDL_INIT_JOYSTICK | SDL_INIT_HAPTIC;
#endif
    if (SDL_Init(sdl_subsystems) < 0) {
        exit_error("Failed to initialize SDL2: %s\n", SDL_GetError());
    }

    fprintf(stdout, "SDL Video Driver: %s\n", SDL_GetCurrentVideoDriver());
    return {};
}

// Rayman 2 is one player's: port 1 has a controller, any pad or the keyboard, with a pak in it. The game reads the
// controllers' status for a pak before it opens its Controller Pak save (the runtime's, librecomp/src/pak.cpp), and with none
// it waits on the save slots' screen for good. ultramodern reports a pak for any Pak but None, and RumblePak is the
// only other it has.
ultramodern::input::connected_device_info_t get_connected_device_info(int controller_num) {
    if (recompinput::players::is_single_player_mode() || recompinput::players::get_player_is_assigned(controller_num)) {
        if (controller_num == 0) {
            return ultramodern::input::connected_device_info_t{
                .connected_device = ultramodern::input::Device::Controller,
                .connected_pak = ultramodern::input::Pak::RumblePak,
            };
        }
    }

    return ultramodern::input::connected_device_info_t{
        .connected_device = ultramodern::input::Device::None,
        .connected_pak = ultramodern::input::Pak::None,
    };
}

SDL_Window* window;
// --window <w>x<h>: the size the window opens at.
static int window_width = 1600;
static int window_height = 1200;

ultramodern::renderer::WindowHandle create_window(ultramodern::gfx_callbacks_t::gfx_data_t) {
    uint32_t flags = SDL_WINDOW_RESIZABLE;

#if defined(__APPLE__)
    flags |= SDL_WINDOW_METAL;
#elif defined(RT64_SDL_WINDOW_VULKAN)
    flags |= SDL_WINDOW_VULKAN;
#endif

    window = SDL_CreateWindow(std::string{ r2::program_name }.c_str(), SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        window_width, window_height, flags);
    if (window == nullptr) {
        exit_error("Failed to create window: %s\n", SDL_GetError());
    }

#if defined(__linux__)
    // On Windows SDL gives the window the executable's icon (icons/app.rc). Elsewhere the window has none until it is
    // given one: icons/icon.bmp, built in (CMakeLists.txt; tools/icon.py makes it).
    if (SDL_Surface* icon = SDL_LoadBMP_RW(SDL_RWFromConstMem(window_icon_bmp, (int)window_icon_bmp_size), 1)) {
        SDL_SetWindowIcon(window, icon);
        SDL_FreeSurface(icon);
    }
#endif

    SDL_SysWMinfo wmInfo;
    SDL_VERSION(&wmInfo.version);
    SDL_GetWindowWMInfo(window, &wmInfo);

#if defined(_WIN32)
    return ultramodern::renderer::WindowHandle{ wmInfo.info.win.window, GetCurrentThreadId() };
#elif defined(__linux__) || defined(__ANDROID__) || defined(__EMSCRIPTEN__)
    // In a browser the window is the page's canvas, sized by the page.
    return ultramodern::renderer::WindowHandle{ window };
#elif defined(__APPLE__)
    SDL_MetalView view = SDL_Metal_CreateView(window);
    return ultramodern::renderer::WindowHandle{ wmInfo.info.cocoa.window, SDL_Metal_GetLayer(view) };
#else
    static_assert(false && "Unimplemented");
#endif
}

void update_gfx(void*) {
    recompinput::handle_events();
}

static r2::AudioResampler audio_resampler;
static SDL_AudioDeviceID audio_device = 0;
static bool audio_primed = false;

// Samples come in at the game's rate and go out at the device's, both stereo floats.
static uint32_t sample_rate = 48000;
static uint32_t output_sample_rate = 48000;
constexpr uint32_t input_channels = 2;
static uint32_t output_channels = 2;

constexpr uint32_t bytes_per_frame = input_channels * sizeof(float);

// The page plays through N64Recomp-browser's audio output (frontend/audio_output.h), not SDL's queue: Emscripten's
// SDL2 plays from the page's thread, where WebGPU's work runs, and its sound broke up whenever that thread was busy.
// Both take and count whole output frames.
#ifdef __EMSCRIPTEN__
static uint64_t get_queued_audio_bytes() {
    return uint64_t(n64recomp_browser::audio::queued_frames()) * output_channels * sizeof(float);
}

static void queue_audio(const float* samples, uint32_t byte_count) {
    n64recomp_browser::audio::queue(samples, byte_count / (output_channels * sizeof(float)));
}
#else
static uint64_t get_queued_audio_bytes() {
    return SDL_GetQueuedAudioSize(audio_device);
}

static void queue_audio(const float* samples, uint32_t byte_count) {
    SDL_QueueAudio(audio_device, samples, byte_count);
}
#endif

void queue_samples(int16_t* audio_data, size_t sample_count) {
    static std::vector<float> input,output;
    if(!sample_count || sample_count%input_channels) return;
    input.resize(sample_count);
    const float volume=recompui::config::sound::get_main_volume()/100.0f;
    for(size_t i=0;i<sample_count;++i) input[i]=float(audio_data[i])*(volume/32768.0f);
    audio_resampler.put(input.data(),input.size(),output);
    if(output.empty())return;
    uint64_t cur_queued_microseconds = get_queued_audio_bytes() / (output_channels * sizeof(float)) * 1000000 / output_sample_rate;
    uint32_t num_bytes_to_queue=uint32_t(output.size()*sizeof(float));
    float* samples_to_queue=output.data();

    // Never decimate arbitrary samples to catch up: that changes pitch and
    // introduces discontinuities. A genuinely stale queue is reset with a ramp.
#ifndef __EMSCRIPTEN__
    static uint64_t underruns=0;
    if(cur_queued_microseconds>250000) {
        SDL_PauseAudioDevice(audio_device,1);SDL_ClearQueuedAudio(audio_device);audio_primed=false;
        cur_queued_microseconds=0;
    }
    if(cur_queued_microseconds==0 && audio_primed) {
        ++underruns;
        RT64::HD::markRenderPressure(5000);
        if(std::getenv("RAYMAN2_HD_DIAGNOSTICS")) fprintf(stderr,"Audio: underrun recovery %llu\n",(unsigned long long)underruns);
        SDL_PauseAudioDevice(audio_device,1);audio_primed=false;
    }
    if(!audio_primed && cur_queued_microseconds==0) {
        const size_t frames=num_bytes_to_queue/(output_channels*sizeof(float));
        const size_t ramp=std::min<size_t>(frames,output_sample_rate/200);
        for(size_t f=0;f<ramp;++f) for(uint32_t c=0;c<output_channels;++c) samples_to_queue[f*output_channels+c]*=float(f)/std::max<size_t>(ramp,1);
    }
#endif
    queue_audio(samples_to_queue, num_bytes_to_queue);
#ifndef __EMSCRIPTEN__
    if(!audio_primed && get_queued_audio_bytes()>=uint64_t(output_sample_rate)*output_channels*sizeof(float)*RT64::HD::audioBufferMs.load()/1000) {
        SDL_PauseAudioDevice(audio_device,0);audio_primed=true;
    }
#endif
}

// What osAiGetLength reads: the frames queued, less a retrace's worth, so that the game makes enough to cover a late
// one.
size_t get_frames_remaining() {
    const float buffer_offset_frames = float(RT64::HD::audioBufferMs.load())*60.0f/1000.0f;
    uint64_t buffered_byte_count = get_queued_audio_bytes();
    buffered_byte_count = buffered_byte_count * 2 * sample_rate / output_sample_rate / output_channels;
    uint32_t frames_per_vi = (sample_rate / 60);
    if (buffered_byte_count > (buffer_offset_frames * bytes_per_frame * frames_per_vi)) {
        buffered_byte_count -= (buffer_offset_frames * bytes_per_frame * frames_per_vi);
    }
    else {
        buffered_byte_count = 0;
    }
    return static_cast<uint32_t>(buffered_byte_count / bytes_per_frame);
}

void update_audio_converter() {
    if(audio_resampler.reset(sample_rate,output_sample_rate,output_channels)) {
        audio_primed=false;
#ifndef __EMSCRIPTEN__
        if(audio_device) {SDL_PauseAudioDevice(audio_device,1);SDL_ClearQueuedAudio(audio_device);}
#endif
    }
}

void set_frequency(uint32_t freq) {
    sample_rate = freq;
    update_audio_converter();
}

void reset_audio(uint32_t output_freq) {
    audio_primed=false;
#ifdef __EMSCRIPTEN__
    output_freq = n64recomp_browser::audio::open(output_channels);
#else
    SDL_AudioSpec spec_desired{
        .freq = (int)output_freq,
        .format = AUDIO_F32,
        .channels = (Uint8)output_channels,
        .silence = 0,
        .samples = 0x200, // 10.7 ms at 48 kHz; the queue maintains a separate reserve
        .padding = 0,
        .size = 0,
        .callback = nullptr,
        .userdata = nullptr
    };

    audio_device = SDL_OpenAudioDevice(nullptr, false, &spec_desired, nullptr, 0);
    if (audio_device == 0) {
        // Said in a message box too: the release is a windowed program, with no console for stderr, so without one it
        // would close without a word on a system with no audio device.
        std::string message = std::string("No audio device could be found. Please make sure an audio device is "
            "available.\nError opening audio device: ") + SDL_GetError();
        ultramodern::error_handling::message_box(message.c_str());
        exit_error("SDL error opening audio device: %s\n", SDL_GetError());
    }
    // Start after the first reserve is queued; opening starts the device paused.
#endif

    output_sample_rate = output_freq;
    update_audio_converter();
}

// The audio microcode, recompiled by RSPRecomp from aspMain.us.toml (tools/recompile.sh). Graphics tasks go to RT64.
extern RspUcodeFunc aspMain_run;

RspUcodeFunc* get_rsp_microcode(const OSTask* task) {
    switch (task->t.type) {
    case M_AUDTASK:
        return aspMain_run;
    default:
        fprintf(stderr, "Unknown task: %" PRIu32 "\n", task->t.type);
        return nullptr;
    }
}

extern "C" void recomp_entrypoint(uint8_t* rdram, recomp_context* ctx);
gpr get_entrypoint_address();

// RDRAM, for --input's change of level.
static uint8_t* game_rdram = nullptr;

static void on_init(uint8_t* rdram, recomp_context*) {
    game_rdram = rdram;
    r2::map_code_sections();
}

std::vector<recomp::GameEntry> supported_games = {
    {
        // XXH3 of Rayman 2: The Great Escape (USA), SHA-1 50558356b059ad3fbaf5fe95380512b9dceaaf52.
        .rom_hash = 0x8b09d8d807f8dcbdULL,
        .internal_name = "Rayman 2",
        .display_name = "Rayman 2: The Great Escape",
        .game_id = u8"rayman2.n64.us.1.0",
        .mod_game_id = "rayman2",
        // The game saves to a Controller Pak (libultra's osPfs calls), which is no save type of the cartridge's: the
        // runtime's file-backed pak (librecomp/src/pak.cpp), in port 1, saves/controllerpak_1.mpk.
        .save_type = recomp::SaveType::None,
        .controller_pak_ports = 0b0001,
        .thumbnail_bytes = std::span<const char>(icon_bytes),
        .is_enabled = true,
        .entrypoint_address = get_entrypoint_address(),
        .entrypoint = recomp_entrypoint,
        .on_init_callback = on_init,
    },
};

// The game's threads by id: libultra's managers and the game's own, numbered as it creates them.
static std::string game_thread_name(const OSThread* t) {
    return "[Game] " + std::to_string(t->id) + " (priority " + std::to_string(t->priority) + ")";
}

// --input <file> (development): scripted port 1 input for unattended runs. Each line is "<seconds> <buttons hex> [x y]",
// seconds counted from the game's first input read, and the last line whose time has passed is held. Lines starting
// with # are comments. A line "<seconds> go <level>" changes level then, as tools/survey.js's go() does on the page:
// the next level's name (lower case, as the game's table has it: learn_10) at 0x800E5D62 and mode 6 at 0x800E5D43, and
// the game loads it as it does at a level's end, its scene transition included. A line "<seconds> mouse <x> <y>" moves
// the mouse that many pixels at each input read from then until the next mouse line, as a Mouse Sensitivity of 100%.
struct ScriptedInput {
    double at;
    uint32_t buttons;
    float x, y;
};
static std::vector<ScriptedInput> input_script;
struct ScriptedLevel {
    double at;
    std::string level;
};
static std::vector<ScriptedLevel> level_script;
static std::vector<ScriptedInput> mouse_script;
// Development-only A/B controls: <seconds> hdset <lighting percent> <vegetation 0/1>.
static std::vector<ScriptedInput> hd_script;
static std::vector<ScriptedInput> model_script;
static double input_quit_at = -1.0;

static void load_input_script(const char* path) {
    FILE* f = fopen(path, "r");
    if (f == nullptr) {
        fprintf(stderr, "--input: can't open %s\n", path);
        return;
    }
    char line[256];
    while (fgets(line, sizeof(line), f) != nullptr) {
        ScriptedInput in{};
        char level[30];
        if (line[0]!='#' && sscanf(line,"%lf %29s",&in.at,level)==2 && strcmp(level,"quit")==0) {
            input_quit_at=in.at;
        }
        else if (line[0] != '#' && sscanf(line, "%lf go %29s", &in.at, level) == 2) {
            level_script.push_back({ in.at, level });
        }
        else if(line[0]!='#' && sscanf(line,"%lf hdmodel %u",&in.at,&in.buttons)==2) {
            model_script.push_back(in);
        }
        else if(line[0]!='#' && sscanf(line,"%lf hdset %f %u",&in.at,&in.x,&in.buttons)==3) {
            hd_script.push_back(in);
        }
        else if (line[0] != '#' && sscanf(line, "%lf mouse %f %f", &in.at, &in.x, &in.y) == 3) {
            mouse_script.push_back(in);
        }
        else if (line[0] != '#' && sscanf(line, "%lf %x %f %f", &in.at, &in.buttons, &in.x, &in.y) >= 2) {
            input_script.push_back(in);
        }
    }
    fclose(f);
}

static bool get_n64_input(int player_index, uint16_t* buttons_out, float* x_out, float* y_out) {
    bool ret = recompinput::profiles::get_n64_input(player_index, buttons_out, x_out, y_out);
    if ((!input_script.empty() || !level_script.empty() || !mouse_script.empty() || !hd_script.empty() || !model_script.empty() || input_quit_at>=0) && player_index == 0) {
        static const auto start = std::chrono::steady_clock::now();
        double now = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
        if(input_quit_at>=0 && now>=input_quit_at) {
            SDL_Event quit{};quit.type=SDL_QUIT;SDL_PushEvent(&quit);input_quit_at=-1;
        }
        static size_t next_hd=0;
        static size_t next_model=0;
        while(next_model<model_script.size() && model_script[next_model].at<=now) {
            RT64::HD::raymanModel=model_script[next_model++].buttons!=0;
            fprintf(stderr,"--input: HD model %s at %.1f s\n",RT64::HD::raymanModel.load()?"on":"off",now);
        }
        while(next_hd<hd_script.size() && hd_script[next_hd].at<=now) {
            const auto& hd=hd_script[next_hd++];
            RT64::HD::lighting=std::clamp(hd.x,0.0f,100.0f)/100.0f;
            RT64::HD::grass=RT64::HD::leaves=RT64::HD::particles=hd.buttons!=0;
            fprintf(stderr,"--input: hdset lighting=%.0f vegetation=%u at %.1f s\n",hd.x,hd.buttons,now);
        }
        static size_t next_level = 0;
        if (next_level < level_script.size() && level_script[next_level].at <= now) {
            // On resume, skip expired test transitions instead of starting several loads at once.
            while (next_level + 1 < level_script.size() && level_script[next_level + 1].at <= now) ++next_level;
            uint8_t* rdram = game_rdram;
            const std::string& level = level_script[next_level++].level;
            for (int i = 0; i < 30; i++) {
                MEM_B(i, (gpr)(int32_t)0x800E5D62) = i < (int)level.size() ? level[i] : 0;
            }
            MEM_B(0, (gpr)(int32_t)0x800E5D43) = 6;
            fprintf(stderr, "--input: go %s at %.1f s\n", level.c_str(), now);
        }
        for (const ScriptedInput& in : input_script) {
            if (in.at <= now) {
                *buttons_out = (uint16_t)in.buttons;
                *x_out = in.x;
                *y_out = in.y;
                ret = true;
            }
        }
        const ScriptedInput* mouse = nullptr;
        for (const ScriptedInput& in : mouse_script) {
            if (in.at <= now) {
                mouse = &in;
            }
        }
        if (mouse != nullptr && (mouse->x != 0.0f || mouse->y != 0.0f)) {
            r2_add_mouse_motion(mouse->x, mouse->y);
        }
    }
    return ret;
}

// RecompFrontend's poll, and the mouse's motion since the last one for mouse look.
static void poll_input() {
    recompinput::poll_inputs();
    r2_poll_mouse();
}

// --boot (development): start the game on the launcher's first frame, as its Start Game option does, so a run
// needs nobody at the window. Needs the ROM already stored. --boot-after <seconds> starts it that long after the
// launcher's first frame instead, as a player who leaves the launcher open first.
static bool autoboot = false;
static double autoboot_after = 0.0;

void on_launcher_update(recompui::LauncherMenu*) {
    static bool done = false;
    if (!autoboot || done) {
        return;
    }
    static const auto first_frame = std::chrono::steady_clock::now();
    if (std::chrono::duration<double>(std::chrono::steady_clock::now() - first_frame).count() < autoboot_after) {
        return;
    }
    done = true;
    std::u8string game_id = supported_games[0].game_id;
    if (!recomp::is_rom_valid(game_id)) {
        fprintf(stderr, "--boot: no valid stored ROM, staying in the launcher\n");
        return;
    }
    recomp::start_game(game_id, "");
    recompui::hide_all_contexts();
}

void on_launcher_init(recompui::LauncherMenu* menu) {
    const recomp::GameEntry& game = supported_games[0];
    auto game_options_menu = menu->init_game_options_menu(game.game_id, game.mod_game_id, game.display_name, game.thumbnail_bytes, recompui::GameOptionsMenuLayout::Left);
    game_options_menu->add_default_options();
}

void enable_texture_pack(recomp::mods::ModContext& context, const recomp::mods::ModHandle& mod) {
    recompui::renderer::enable_texture_pack(context, mod);
}

void disable_texture_pack(recomp::mods::ModContext&, const recomp::mods::ModHandle& mod) {
    recompui::renderer::disable_texture_pack(mod);
}

void reorder_texture_pack(recomp::mods::ModContext&) {
    recompui::renderer::trigger_texture_pack_update();
}

void install_crash_trace();
void print_stacks_after(double seconds);

int main(int argc, char** argv) {
    install_crash_trace();
    std::filesystem::path launch_game;
#ifdef _WIN32
    int wide_argc=0;wchar_t** wide_argv=CommandLineToArgvW(GetCommandLineW(),&wide_argc);
#endif
    const auto argument_path=[&](int index,size_t prefix=0) {
#ifdef _WIN32
        if(wide_argv && index<wide_argc)return std::filesystem::absolute(std::filesystem::path(wide_argv[index]+prefix));
#endif
        return std::filesystem::absolute(std::filesystem::u8path(argv[index]+prefix));
    };
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--game") == 0 && i+1<argc) {
            launch_game=argument_path(++i);autoboot=true;
        }
        else if (strncmp(argv[i], "--game=", 7) == 0) {
            launch_game=argument_path(i,7);autoboot=true;
        }
        else if (strcmp(argv[i], "--boot") == 0) {
            autoboot = true;
        }
        else if (strcmp(argv[i], "--boot-after") == 0 && i + 1 < argc) {
            autoboot = true;
            autoboot_after = atof(argv[++i]);
        }
        else if (strcmp(argv[i], "--input") == 0 && i + 1 < argc) {
            load_input_script(argv[++i]);
        }
        else if (strcmp(argv[i], "--window") == 0 && i + 1 < argc) {
            sscanf(argv[++i], "%dx%d", &window_width, &window_height);
        }
        else if (strcmp(argv[i], "--stacks") == 0 && i + 1 < argc) {
            print_stacks_after(atof(argv[++i]));
        }
    }

#ifdef _WIN32
    if(wide_argv)LocalFree(wide_argv);
#endif
    recomp::Version project_version{};
    if (!recomp::Version::from_string(version_string, project_version)) {
        ultramodern::error_handling::message_box(("Invalid version string: " + version_string).c_str());
        return EXIT_FAILURE;
    }

#if (defined(__linux__) || defined(_WIN32)) && !defined(__EMSCRIPTEN__)
    // RecompFrontend finds assets/ (and portable.txt) in the working directory, which a desktop launcher, a shortcut
    // or a shell elsewhere doesn't set to the release's folder: when assets/ isn't there, work from the program's own
    // folder. Without assets/ the launcher throws on its first frame and the program closes. A dev build run from the
    // repo's root keeps the root, which is where assets/ is.
    {
        std::error_code ec;
        if (!std::filesystem::is_directory("assets", ec)) {
#ifdef _WIN32
            wchar_t exe_path[MAX_PATH];
            DWORD exe_len = GetModuleFileNameW(nullptr, exe_path, MAX_PATH);
            std::filesystem::path exe_dir = std::filesystem::path(std::wstring(exe_path, exe_len)).parent_path();
            // is_directory left its "not found" in ec.
            ec = exe_len == 0 || exe_len == MAX_PATH ? std::make_error_code(std::errc::filename_too_long) : std::error_code{};
#else
            std::filesystem::path exe_dir = std::filesystem::read_symlink("/proc/self/exe", ec).parent_path();
#endif
            if (!ec && std::filesystem::is_directory(exe_dir / "assets", ec)) {
                std::filesystem::current_path(exe_dir, ec);
            }
        }
    }
#endif

#ifdef _WIN32
    timeBeginPeriod(1);
    SetConsoleOutputCP(CP_UTF8);
    // wasapi; directsound has had sample queueing issues. One already set wins, so a test can record the game's sound
    // with SDL's disk driver (SDL_AUDIODRIVER=disk, SDL_DISKAUDIOFILE) instead of playing it.
    SDL_setenv("SDL_AUDIODRIVER", "wasapi", false);
#endif

#ifndef __EMSCRIPTEN__
    NFD_Init();
#endif

    recompui::programconfig::set_program_name(std::string{ r2::program_name });
    recompui::programconfig::set_program_id(std::u8string{ r2::program_id });

    const auto data_folder=recompui::file::get_app_folder_path();
    launcher_support::seed_defaults(data_folder);
    if(const char* managed=std::getenv("RECOMPLAUNCHER");managed && std::strcmp(managed,"1")==0) {
        std::error_code error;std::filesystem::create_directories(data_folder/"logs",error);
        if(!error) {
#ifdef _WIN32
            FILE* stream=nullptr;_wfreopen_s(&stream,(data_folder/L"logs"/L"game.log").c_str(),L"w",stderr);
#else
            std::freopen((data_folder/"logs"/"game.log").c_str(),"w",stderr);
#endif
        }
    }
    // From here a crash in a Windows build writes a report and a minidump into the config folder and names them in a
    // box (crash_report.cpp).
    crash_report::install(std::getenv("RECOMPLAUNCHER_DATA")?data_folder/"logs":data_folder,
        std::string{ r2::program_name } + " v" + version_string);


    SDL_InitSubSystem(SDL_INIT_AUDIO);
    reset_audio(48000);

    std::u8string controller_db_path = (recompui::file::get_program_path() / "recompcontrollerdb.txt").u8string();
    if (SDL_GameControllerAddMappingsFromFile(reinterpret_cast<const char*>(controller_db_path.c_str())) < 0) {
        fprintf(stderr, "Failed to load controller mappings: %s\n", SDL_GetError());
    }

    recompui::register_primary_font("ChiaroNormal.otf", "Chiaro");
    recompui::register_extra_font("ChiaroBold.otf");

    recomp::register_config_path(recompui::file::get_app_folder_path());

    for (const auto& game : supported_games) {
        recomp::register_game(game);
    }

#if defined(_WIN32) && defined(R2_EMBEDDED_ROM)
    // RCDATA remains mapped in the executable for the entire process lifetime.
    HMODULE module=GetModuleHandleW(nullptr);
    HRSRC image=FindResourceW(module,L"RAYMAN2_ROM",MAKEINTRESOURCEW(10));
    HGLOBAL loaded=image?LoadResource(module,image):nullptr;
    const auto* bytes=loaded?static_cast<const uint8_t*>(LockResource(loaded)):nullptr;
    const DWORD size=image?SizeofResource(module,image):0;
    if(!bytes || !recomp::register_embedded_rom(supported_games[0].game_id,{bytes,size})) {
        throw std::runtime_error("The embedded Rayman 2 image is missing or does not match the supported game.");
    }
    fprintf(stderr,"Embedded Rayman 2 image validated (%lu bytes)\n",static_cast<unsigned long>(size));
#endif

    if(!launch_game.empty()) {
        const auto result=recomp::select_rom(launch_game,supported_games[0].game_id);
        if(result!=recomp::RomValidationError::Good) {
            fprintf(stderr,"The selected copy could not be imported. Use Rayman 2 USA revision 1.0 (.z64, .n64, .v64, or a ZIP containing one ROM). Error %d.\n",int(result));
            return 2;
        }
        recomp::check_all_stored_roms();
        fprintf(stderr,"Launcher: supported game imported and ready\n");
    }
    hd_textures::start_bundled_worker(data_folder);
    recompui::register_ui_exports();

    r2::register_overlays();
    r2::register_patches();

    // One player, on any pad or the keyboard.
    recompinput::players::set_single_player_mode(true);

    r2::init_config();

    recompui::register_launcher_init_callback(on_launcher_init);
    recompui::register_launcher_update_callback(on_launcher_update);

    recomp::rsp::callbacks_t rsp_callbacks{
        .get_rsp_microcode = get_rsp_microcode,
    };

    // Skip Buffering: RT64 presents a framebuffer once the game swaps to it at a VI. Present Early, which shows one as
    // soon as a task fills it, is untried with this game.
    ultramodern::renderer::callbacks_t renderer_callbacks{
        .create_render_context = [](uint8_t* rdram, ultramodern::renderer::WindowHandle window_handle, bool developer_mode) {
            // Render to RAM: RT64's exact copy, each display list's frame in RDRAM before the game goes on, on the page
            // too, where each copy waits 5-6 ms for the browser's readback. The game's CPU writes into frames it drew:
            // the scene transition blacks the last one out in blotches, a pass each retrace once the RDP is done, and
            // RT64 shows those writes by comparing RDRAM with its copy (RT64_STRETCH_CPU_CHANGES, CMakeLists.txt). With
            // the copy a list late, each of 7 transitions in a play wrote to a framebuffer whose copy was still pending
            // (RT64's console report), where a black word written over a black one would get the frame instead.
            recompui::renderer::set_render_to_ram(true);
            return recompui::renderer::create_render_context(rdram, window_handle, ultramodern::renderer::PresentationMode::SkipBuffering, developer_mode);
        },
    };

    ultramodern::gfx_callbacks_t gfx_callbacks{
        .create_gfx = create_gfx,
        .create_window = create_window,
        .update_gfx = update_gfx,
    };

    ultramodern::audio_callbacks_t audio_callbacks{
        .queue_samples = queue_samples,
        .get_frames_remaining = get_frames_remaining,
        .set_frequency = set_frequency,
    };

    ultramodern::input::callbacks_t input_callbacks{
        .poll_input = poll_input,
        .get_input = get_n64_input,
        .set_rumble = recompinput::set_rumble,
        .get_connected_device_info = get_connected_device_info,
    };

    ultramodern::events::callbacks_t thread_callbacks{
        .vi_callback = [] { recompinput::update_rumble();if(game_rdram) {uint8_t* rdram=game_rdram;RT64::HD::gameplay=MEM_BU(0,(gpr)(int32_t)0x800E5D43)==9;} },
        .gfx_init_callback = nullptr,
    };

    ultramodern::error_handling::callbacks_t error_handling_callbacks{
        .message_box = recompui::message_box,
    };

    // Texture packs: an .rtz holding an rt64.json.
    recomp::mods::ModContentType texture_pack_content_type{
        .content_filename = "rt64.json",
        .allow_runtime_toggle = true,
        .on_enabled = enable_texture_pack,
        .on_disabled = disable_texture_pack,
        .on_reordered = reorder_texture_pack,
    };
    auto texture_pack_content_type_id = recomp::mods::register_mod_content_type(texture_pack_content_type);
    recomp::mods::register_mod_container_type("rtz", std::vector{ texture_pack_content_type_id }, false);

    // Value-initialized: the runtime calls create_window only while cfg.window_handle is empty.
    recomp::Configuration cfg{};
    cfg.project_version = project_version;
    cfg.rsp_callbacks = rsp_callbacks;
    cfg.renderer_callbacks = renderer_callbacks;
    cfg.audio_callbacks = audio_callbacks;
    cfg.input_callbacks = input_callbacks;
    cfg.gfx_callbacks = gfx_callbacks;
    cfg.events_callbacks = thread_callbacks;
    cfg.error_handling_callbacks = error_handling_callbacks;
    cfg.threads_callbacks = { .get_game_thread_name = game_thread_name };
    recomp::start(cfg);

#ifndef __EMSCRIPTEN__
    NFD_Quit();
#endif

#ifdef _WIN32
    timeEndPeriod(1);
#endif

    return EXIT_SUCCESS;
}
