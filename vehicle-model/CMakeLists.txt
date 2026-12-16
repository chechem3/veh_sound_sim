cmake_minimum_required(VERSION 3.18)
project(veh_model C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(veh_model SHARED
    src/veh_model.c
    src/veh_tire_mf.c
)
target_include_directories(veh_model
    PUBLIC include
)
target_compile_definitions(veh_model PRIVATE VEH_MODEL_BUILD_SHARED)

if(MSVC)
    # 本机代码页 936：含中文注释的源码必须按 UTF-8 编译，否则报 C4819
    target_compile_options(veh_model PRIVATE /utf-8 /W4)
else()
    target_compile_options(veh_model PRIVATE -Wall -Wextra)
endif()

add_executable(veh_model_test test/veh_model_test.c)
target_link_libraries(veh_model_test PRIVATE veh_model)
target_compile_options(veh_model_test PRIVATE
    $<$<C_COMPILER_ID:MSVC>:/utf-8>
)

enable_testing()
add_test(NAME model_smoke COMMAND veh_model_test)
