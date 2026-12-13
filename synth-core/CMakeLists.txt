cmake_minimum_required(VERSION 3.18)
project(veh_sound C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(veh_sound SHARED
    src/veh_synth.c
    src/veh_tire.c
    third_party/gj26/src/car_synth.c
)
target_include_directories(veh_sound
    PUBLIC include third_party/gj26/include
)
target_compile_definitions(veh_sound PRIVATE VEH_SOUND_BUILD_SHARED)

if(MSVC)
    # 本机代码页 936：含中文注释的源码必须按 UTF-8 编译，否则报 C4819
    target_compile_options(veh_sound PRIVATE /utf-8 /W4)
else()
    target_compile_options(veh_sound PRIVATE -Wall -Wextra)
endif()

add_executable(veh_synth_test test/veh_synth_test.c)
target_link_libraries(veh_synth_test PRIVATE veh_sound)
target_compile_options(veh_synth_test PRIVATE
    $<$<C_COMPILER_ID:MSVC>:/utf-8>
)

enable_testing()
add_test(NAME smoke COMMAND veh_synth_test)
