cmake_minimum_required(VERSION 3.20)
project(SuperMarioBros3Recomp C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
set(NESRECOMP_GAME_VERSION "0.2.5" CACHE STRING "Game release version")

# Qualified normal-paced Windows x64 play retains an explicit LLE build option.
if(WIN32 AND CMAKE_SIZEOF_VOID_P EQUAL 8 AND
   CMAKE_SYSTEM_PROCESSOR MATCHES "^(AMD64|amd64|x86_64)$")
    set(NESRECOMP_PPU_IMPL "FRAME" CACHE STRING "Cycle PPU implementation (LLE, HLE or FRAME)")
    option(NESRECOMP_APU_OPERATION "Use the native APU operation profile" ON)
    option(NESRECOMP_NATIVE_WAIT_LOOPS "Use qualified native wait operations" ON)
endif()

set(NESRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/nesrecomp" CACHE PATH "NESRecomp engine checkout")

# nesrecomp/ and recomp-ui/ are git submodules (see .gitmodules); the pinned
# commit is the gitlink recorded in this repo. After cloning run setup.sh/.bat
# (git submodule update --init) to fetch them at the recorded commits.

set(NESRECOMP_BACKEND "cycle" CACHE STRING "CPU backend: cycle or legacy")
set_property(CACHE NESRECOMP_BACKEND PROPERTY STRINGS cycle legacy)
if(NESRECOMP_BACKEND STREQUAL "cycle")
    set(NESRECOMP_ROM "" CACHE FILEPATH "ROM image to recompile (not distributed)")
    set(NESRECOMP_CYCLE_SEEDS "${CMAKE_CURRENT_SOURCE_DIR}/cyc_seeds.txt" CACHE FILEPATH "Cycle coverage seeds")
    set(NESRECOMP_HOST_COMPILER "" CACHE FILEPATH "Optional prebuilt host NESRecomp compiler")
    if(NOT EXISTS "${NESRECOMP_ROM}")
        message(FATAL_ERROR "Set NESRECOMP_ROM to the original ROM image for this title")
    endif()
    find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
    execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/verify_usa_rom.py"
        --rom "${NESRECOMP_ROM}" --crc A0B0B742 --mapper 4 --title "Super Mario Bros. 3"
        RESULT_VARIABLE _usa_rom_result)
    if(NOT _usa_rom_result EQUAL 0)
        message(FATAL_ERROR "The North American ROM profile is required for this build")
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/tools/verify_usa_rom.py" "${NESRECOMP_ROM}")
    include("${NESRECOMP_ROOT}/runner/cyc/project.cmake")
    nesrecomp_add_cycle_game(SuperMarioBros3Recomp
        ROM "${NESRECOMP_ROM}"
        GAME_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/game.toml"
        RECOMPILER "${NESRECOMP_HOST_COMPILER}"
        SEED_FILE "${NESRECOMP_CYCLE_SEEDS}"
        MODS GAME_ID "super-mario-bros-3-usa"
        HOST_EXTRAS "${CMAKE_CURRENT_SOURCE_DIR}/game_widescreen.c"
        PLAYERS 2
        BOXART "${CMAKE_CURRENT_SOURCE_DIR}/boxart.tga")
    target_include_directories(SuperMarioBros3Recomp PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")
    add_custom_command(TARGET SuperMarioBros3Recomp POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_directory
            "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded"
            "$<TARGET_FILE_DIR:SuperMarioBros3Recomp>/mods")
    return()
elseif(NOT NESRECOMP_BACKEND STREQUAL "legacy")
    message(FATAL_ERROR "NESRECOMP_BACKEND must be cycle or legacy")
endif()

include(${NESRECOMP_ROOT}/runner/runner.cmake)

list(APPEND CMAKE_PREFIX_PATH "${NESRECOMP_ROOT}/runner/external/SDL2/cmake")
find_package(SDL2 REQUIRED)

file(GLOB SMB3_GEN CONFIGURE_DEPENDS
    "${CMAKE_SOURCE_DIR}/generated/super-mario-bros-3_full*.c"
)

add_executable(SuperMarioBros3Recomp
    ${NESRECOMP_RUNNER_SOURCES}
    extras.c
    ${SMB3_GEN}
    generated/super-mario-bros-3_dispatch.c
)

target_compile_definitions(SuperMarioBros3Recomp PRIVATE NESRECOMP_SPLIT_PARTS_EXTERNAL)

target_include_directories(SuperMarioBros3Recomp PRIVATE
    ${NESRECOMP_RUNNER_INCLUDE_DIRS}
    ${CMAKE_SOURCE_DIR}
    ${SDL2_INCLUDE_DIRS}
)

target_link_libraries(SuperMarioBros3Recomp PRIVATE ${SDL2_LIBRARIES})

# Standup diagnostics: record the C caller chain in dispatch-miss ring records
# (queried over TCP). Drop before release builds.
target_compile_definitions(SuperMarioBros3Recomp PRIVATE RECOMP_STACK_TRACKING)

if(WIN32)
    target_link_libraries(SuperMarioBros3Recomp PRIVATE ws2_32)
    add_custom_command(TARGET SuperMarioBros3Recomp POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${NESRECOMP_ROOT}/runner/external/SDL2/lib/x64/SDL2.dll"
            "$<TARGET_FILE_DIR:SuperMarioBros3Recomp>"
    )
endif()

if(MSVC)
    target_compile_options(SuperMarioBros3Recomp PRIVATE /W3 /WX- /bigobj)
    target_compile_options(SuperMarioBros3Recomp PRIVATE /wd4102)
endif()

# ---- Pre-boot GUI launcher (recomp-ui / Dear ImGui) ----
# recomp-ui/ is a directory junction -> the shared recomp-ui checkout.
set(NESRECOMP_RECOMP_UI "${CMAKE_CURRENT_SOURCE_DIR}/recomp-ui" CACHE PATH "recomp-ui checkout")
include("${NESRECOMP_RECOMP_UI}/recomp_ui.cmake")
recomp_target_launcher_ui(SuperMarioBros3Recomp CONSOLE nes)
