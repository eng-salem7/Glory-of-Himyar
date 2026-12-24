cmake_minimum_required(VERSION 3.20)
project(GloryOfHimyarCore LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(glory_core STATIC
    Source/GloryOfHimyarCore/src/CombatSystem.cpp
    Source/GloryOfHimyarCore/src/CampaignSystem.cpp
)
target_include_directories(glory_core PUBLIC
    Source/GloryOfHimyarCore/include
)
target_compile_options(glory_core PRIVATE -Wall -Wextra -Wpedantic)

add_executable(glory_tests
    Tests/main_tests.cpp
)
target_link_libraries(glory_tests PRIVATE glory_core)
target_compile_options(glory_tests PRIVATE -Wall -Wextra -Wpedantic)

enable_testing()
add_test(NAME GloryOfHimyarCoreTests COMMAND glory_tests)
