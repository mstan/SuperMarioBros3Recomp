cmake_minimum_required(VERSION 3.20)
project(SuperMarioBros3Recomp C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

set(NESRECOMP_ROOT ${CMAKE_SOURCE_DIR}/nesrecomp)

# nesrecomp/ and recomp-ui/ are git submodules (see .gitmodules); the pinned
# commit is the gitlink recorded in this repo. After cloning run setup.sh/.bat
# (git submodule update --init) to fetch them at the recorded commits.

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
include(${CMAKE_SOURCE_DIR}/recomp-ui/recomp_ui.cmake)
recomp_target_launcher_ui(SuperMarioBros3Recomp)
