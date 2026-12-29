# SPDX-License-Identifier: MPL-2.0
# Reuse the build-tree regressions against the installed CLI and its runtime.
function(check_installed_windows step evidence)
  execute_process(
    COMMAND ${ARGN}
    WORKING_DIRECTORY "${ANOSECUREKIT_CLI_WORK_DIR}"
    RESULT_VARIABLE result
    OUTPUT_VARIABLE output
    OUTPUT_STRIP_TRAILING_WHITESPACE
    TIMEOUT 180)
  if(NOT result STREQUAL "0" OR NOT output STREQUAL evidence)
    message(FATAL_ERROR "Installed Windows ${step} check failed (exit ${result} or missing success marker)")
  endif()
  message(STATUS "Installed Windows ${step}: ${evidence}")
endfunction()

check_installed_windows(paths "-- Korean CLI paths passed for SKF1 and SKP1"
  "${CMAKE_COMMAND}"
  "-DANOSECUREKIT_CLI=${ANOSECUREKIT_CLI}"
  "-DANOSECUREKIT_EXPECTED_VERSION=${ANOSECUREKIT_EXPECTED_VERSION}"
  -DANOSECUREKIT_KOREAN_PATHS_ONLY=ON
  -P "${CMAKE_CURRENT_LIST_DIR}/../cli/check_cli.cmake")

check_installed_windows(console "PASS: native isolated Win32 console input, CP949 and UTF-8 round trips"
  "${ANOSECUREKIT_INSTALLED_WINDOWS_PYTHON}"
  "${CMAKE_CURRENT_LIST_DIR}/../cli/check_windows_console.py" "${ANOSECUREKIT_CLI}")
