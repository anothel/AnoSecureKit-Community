// SPDX-License-Identifier: MPL-2.0
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>

#include "../../src/file_detail.hpp"
#include "anosecurekit/error.hpp"

#if defined(ANOSECUREKIT_SHARED)
// The DLL hides file_io internals. Its test-only copy needs these two
// failure exits from file_crypto.cpp. Neither path may yield a passing test.
namespace anosecurekit::detail
{
[[noreturn]] void throw_backend_failure(const char *message)
{
	throw std::runtime_error(message);
}

[[noreturn]] void throw_invalid_packet()
{
	throw std::runtime_error("Unexpected packet operation");
}
} // namespace anosecurekit::detail
#endif

namespace
{
namespace fs = std::filesystem;

struct TempOutput
{
	anosecurekit::detail::OutputFile file = anosecurekit::detail::open_unique_temp_output(fs::current_path() / L"inheritance");

	~TempOutput()
	{
		file.discard();
		anosecurekit::detail::remove_quietly(file.path());
	}
};

bool check_commit_collision()
{
	TempOutput winner;
	winner.file.write(std::array{std::byte{'W'}});
	winner.file.close();
	auto destination = winner.file.path();
	destination += L".out";
	anosecurekit::detail::ensure_output_does_not_exist(destination);
	fs::path staged_path;
	{
		TempOutput staged{anosecurekit::detail::open_unique_temp_output(destination)};
		staged_path = staged.file.path();
		staged.file.write(std::array{std::byte{'S'}});
		staged.file.flush();
		staged.file.close();

		// Interleave a competing publication after the SDK precheck, without
		// timing a thread. The original link witnesses identity and contents.
		fs::create_hard_link(winner.file.path(), destination);
		struct LinkGuard
		{
			const fs::path &path;
			~LinkGuard()
			{
				anosecurekit::detail::remove_quietly(path);
			}
		} guard{destination};
		try
		{
			anosecurekit::detail::commit_temp_file(staged_path, destination);
			return false;
		}
		catch (const anosecurekit::error &e)
		{
			if (e.code() != anosecurekit::error_code::invalid_input || std::string_view(e.what()) != "Output file already exists")
			{
				return false;
			}
		}
		if (!fs::equivalent(destination, winner.file.path()) || fs::file_size(destination) != 1 ||
		    std::ifstream(destination, std::ios::binary).get() != 'W')
		{
			return false;
		}
	}
	// TempOutput performs the caller's discard/remove sequence from file.cpp.
	return !fs::exists(staged_path) && !fs::exists(destination);
}

// A live writer prevents a share-zero open, even when it allows other
// writers. Only an actual sharing violation counts as a positive control.
DWORD exclusive_open(const fs::path &path)
{
	HANDLE handle = CreateFileW(path.c_str(), GENERIC_WRITE, 0, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
	if (handle == INVALID_HANDLE_VALUE)
	{
		return GetLastError();
	}
	return CloseHandle(handle) ? ERROR_SUCCESS : ERROR_INVALID_HANDLE;
}

int run_parent()
{
	TempOutput sdk;
	TempOutput control;
	const auto &path = sdk.file.path();
	const auto &other = control.file.path();
	control.file.close();
	if (exclusive_open(path) != ERROR_SHARING_VIOLATION || exclusive_open(other) != ERROR_SUCCESS)
	{
		return 1;
	}

	std::wstring exe(32768, L'\0');
	const DWORD length = GetModuleFileNameW(nullptr, exe.data(), static_cast<DWORD>(exe.size()));
	if (length == 0 || length >= exe.size())
	{
		return 2;
	}
	exe.resize(length);
	std::wstring command = L"\"" + exe + L"\" --child \"" + path.native() + L"\" \"" + other.native() + L"\"";
	SECURITY_ATTRIBUTES security{sizeof(SECURITY_ATTRIBUTES), nullptr, TRUE};
	HANDLE inherited = CreateFileW(other.c_str(), GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &security, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
	if (inherited == INVALID_HANDLE_VALUE)
	{
		return 3;
	}

	// Inheritance occurs at creation. Resume only after both parent writers
	// have closed so that only the child's handles can affect the probes.
	STARTUPINFOW startup{};
	startup.cb = sizeof(startup);
	PROCESS_INFORMATION child{};
	const BOOL created = CreateProcessW(exe.c_str(), command.data(), nullptr, nullptr, TRUE, CREATE_SUSPENDED, nullptr, nullptr, &startup, &child);
	const BOOL closed = CloseHandle(inherited);
	sdk.file.discard();
	if (!created)
	{
		return 4;
	}
	DWORD exit_code = 0;
	const bool finished = ResumeThread(child.hThread) != static_cast<DWORD>(-1) && WaitForSingleObject(child.hProcess, 15000) == WAIT_OBJECT_0;
	if (!finished)
	{
		TerminateProcess(child.hProcess, 5);
		WaitForSingleObject(child.hProcess, 5000);
	}
	const BOOL queried = GetExitCodeProcess(child.hProcess, &exit_code);
	CloseHandle(child.hThread);
	CloseHandle(child.hProcess);
	if (!finished || !queried || !closed || exit_code != 0)
	{
		std::cerr << "Child probe exit code: " << exit_code << '\n';
		return 5;
	}
	return exclusive_open(path) == ERROR_SUCCESS && exclusive_open(other) == ERROR_SUCCESS ? 0 : 6;
}
} // namespace

int wmain(int argc, wchar_t **argv)
{
	if (argc == 4 && std::wstring(argv[1]) == L"--child")
	{
		if (exclusive_open(argv[3]) != ERROR_SHARING_VIOLATION)
		{
			return 10;
		}
		return exclusive_open(argv[2]) == ERROR_SUCCESS ? 0 : 11;
	}
	if (argc != 1)
	{
		return 12;
	}
	if (!check_commit_collision())
	{
		std::cerr << "SDK commit collision check failed\n";
		return 13;
	}
	return run_parent();
}
