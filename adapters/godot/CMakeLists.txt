cmake_minimum_required(VERSION 3.20)
project(trek_godot LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(GODOT_CPP_DIR "" CACHE PATH "Path to the godot-cpp 4.6 source checkout")
if(NOT EXISTS "${GODOT_CPP_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "Set GODOT_CPP_DIR to a godot-cpp 4.6 checkout")
endif()
add_subdirectory("${GODOT_CPP_DIR}" godot-cpp)
add_library(trek_godot SHARED trek_effort.cpp)
target_include_directories(trek_godot PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../../core")
target_link_libraries(trek_godot PRIVATE godot-cpp)
configure_file(trek.gdextension "${CMAKE_CURRENT_SOURCE_DIR}/../../runtime/native/trek.gdextension" COPYONLY)
set_target_properties(trek_godot PROPERTIES
    PREFIX "lib"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../../runtime/native/bin"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../../runtime/native/bin")
