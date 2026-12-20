// SPDX-License-Identifier: MPL-2.0
#include "commands.hpp"

#ifdef _WIN32
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

#include <windows.h>

int wmain(int argc, wchar_t **native)
{
	// Preserve the process code page for text and AAD. Paths use native directly.
	try
	{
		std::vector<std::string> storage(static_cast<std::size_t>(argc));
		std::vector<char *> args;
		for (int i = 0; i < argc; ++i)
		{
			const int size = WideCharToMultiByte(CP_ACP, 0, native[i], -1, nullptr, 0, nullptr, nullptr);
			if (size <= 0)
				throw std::runtime_error("argument conversion failed");
			auto &value = storage[static_cast<std::size_t>(i)];
			value.resize(static_cast<std::size_t>(size));
			if (WideCharToMultiByte(CP_ACP, 0, native[i], -1, value.data(), size, nullptr, nullptr) != size)
				throw std::runtime_error("argument conversion failed");
			args.push_back(value.data());
		}
		args.push_back(nullptr);
		return anosecurekit::cli::run(argc, args.data(), native);
	}
	catch (...)
	{
		std::fputs("failed to prepare arguments\n", stderr);
		return 1;
	}
}
#else
int main(int argc, char **argv)
{
	return anosecurekit::cli::run(argc, argv);
}
#endif
