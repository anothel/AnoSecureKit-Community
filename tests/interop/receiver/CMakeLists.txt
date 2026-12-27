# SPDX-License-Identifier: MPL-2.0
cmake_minimum_required(VERSION 3.20)
project(installed_receiver LANGUAGES CXX)

if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux" OR CMAKE_CROSSCOMPILING)
  message(FATAL_ERROR "The receiver test requires a native Linux build")
endif()

if(NOT IS_DIRECTORY "${ASK_PREFIX}")
  message(FATAL_ERROR "Set ASK_PREFIX to the installed AnoSecureKit SDK directory")
endif()
file(REAL_PATH "${ASK_PREFIX}" install_prefix)
set(anosecurekit_DIR "${install_prefix}/lib/cmake/anosecurekit")
find_package(anosecurekit 0.4.1 EXACT CONFIG REQUIRED
  PATHS "${anosecurekit_DIR}" NO_DEFAULT_PATH)
find_package(Threads REQUIRED)

add_executable(ask_receiver test.cpp)
target_compile_features(ask_receiver PRIVATE cxx_std_20)
target_link_libraries(ask_receiver PRIVATE anosecurekit::anosecurekit Threads::Threads)

enable_testing()
add_test(NAME ask_receiver COMMAND ask_receiver)
set_tests_properties(ask_receiver PROPERTIES TIMEOUT 90)
