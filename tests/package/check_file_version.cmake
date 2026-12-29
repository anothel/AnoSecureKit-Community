# SPDX-License-Identifier: MPL-2.0

function(check_file_version path)
  if(NOT EXISTS "${path}" OR IS_DIRECTORY "${path}")
    message(FATAL_ERROR "Expected one packaged file for version check: ${path}")
  endif()
  set(expected "${ANOSECUREKIT_PROJECT_VERSION}.${ANOSECUREKIT_BUILD_NUMBER}")
  if(WIN32)
    # Inspect the fixed fields as well as the strings shown by Explorer.
    execute_process(
      COMMAND "${CMAKE_COMMAND}" -E env "ASK_VERSION_PATH=${path}"
        powershell.exe -NoProfile -NonInteractive -Command [=[
          $ErrorActionPreference = 'Stop'
          $v = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($env:ASK_VERSION_PATH)
          $v.FileVersion
          $v.ProductVersion
          $v.FileMajorPart, $v.FileMinorPart, $v.FileBuildPart, $v.FilePrivatePart -join '.'
          $v.ProductMajorPart, $v.ProductMinorPart, $v.ProductBuildPart, $v.ProductPrivatePart -join '.'
        ]=]
      RESULT_VARIABLE result OUTPUT_VARIABLE actual OUTPUT_STRIP_TRAILING_WHITESPACE)
    string(REPLACE "\r\n" "\n" actual "${actual}")
    set(want "${expected}\n${ANOSECUREKIT_PROJECT_VERSION}\n${expected}\n${ANOSECUREKIT_PROJECT_VERSION}.0")
    if(NOT result STREQUAL "0" OR NOT actual STREQUAL want)
      message(FATAL_ERROR "Unexpected Windows version for ${path}: expected ${want}, got ${actual}")
    endif()
  elseif(CMAKE_HOST_SYSTEM_NAME STREQUAL "Linux")
    execute_process(COMMAND readelf -p .anosecurekit.version "${path}"
      RESULT_VARIABLE result OUTPUT_VARIABLE dump OUTPUT_STRIP_TRAILING_WHITESPACE)
    string(REGEX REPLACE "^.*\\][ \t]+" "" actual "${dump}")
    if(NOT result STREQUAL "0" OR NOT actual STREQUAL expected)
      message(FATAL_ERROR "Expected ELF file version ${expected} in ${path}, got ${actual}")
    endif()
  endif()
  message(STATUS "Verified ${path} file version ${expected}")
endfunction()
