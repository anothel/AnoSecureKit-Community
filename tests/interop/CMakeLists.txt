# SPDX-License-Identifier: MPL-2.0
cmake_minimum_required(VERSION 3.20)
project(installed_exchange LANGUAGES CXX)
# vcpkg forwards this path through a CMake macro on Windows.
file(TO_CMAKE_PATH "${ASK_PREFIX}" install_prefix)
find_package(anosecurekit CONFIG REQUIRED PATHS "${install_prefix}/lib/cmake/anosecurekit" NO_DEFAULT_PATH)
add_executable(exchange main.cpp)
target_compile_features(exchange PRIVATE cxx_std_20)
target_link_libraries(exchange PRIVATE anosecurekit::anosecurekit)
