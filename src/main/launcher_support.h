#pragma once
#include <filesystem>
#include <fstream>
#include <vector>
#include <algorithm>
#include "librecomp/game.hpp"

namespace launcher_support {
inline void seed_defaults(const std::filesystem::path& data) {
    std::error_code error;std::filesystem::create_directories(data,error);
    for(const auto* name:{"graphics.json","sound.json","general.json"}) {
        const auto source=std::filesystem::path("defaults")/name;
        if(std::filesystem::exists(source,error) && !std::filesystem::exists(data/name,error))
            std::filesystem::copy_file(source,data/name,std::filesystem::copy_options::skip_existing,error);
    }
}
}
