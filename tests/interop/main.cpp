// SPDX-License-Identifier: MPL-2.0
#include <anosecurekit/error.hpp>
#include <anosecurekit/file.hpp>

#include <filesystem>
#include <string_view>

namespace ask = anosecurekit;
namespace fs = std::filesystem;

#ifdef _WIN32
int wmain(int argc, wchar_t **argv)
#else
int main(int argc, char **argv)
#endif
{
	if (argc < 2)
		return 2;

	const auto mode = fs::path(argv[1]).string();
	const bool verify = mode == "verify";
	if (argc != (verify ? 5 : 6))
		return 2;

	const auto format = fs::path(argv[2]).string();
	const fs::path input(argv[3]);
	const fs::path output = verify ? fs::path{} : fs::path(argv[4]);
	const auto text = fs::path(argv[argc - 1]).string();
	const auto aad = std::as_bytes(std::span(text.data(), text.size()));

	// Fixed synthetic credentials match cross_os_restore.py.
	ask::key256 key{};
	key.fill(std::byte{0xab});
	constexpr std::string_view password = "synthetic password";
	const auto secret = std::as_bytes(std::span(password.data(), password.size()));
	try
	{
		if (mode == "seal" && format == "SKF1")
			ask::seal_file(input, output, key, aad);
		else if (mode == "open" && format == "SKF1")
			ask::open_file(input, output, key, aad);
		else if (verify && format == "SKF1")
			ask::verify_file(input, key, aad);
		else if (mode == "seal" && format == "SKP1")
			ask::seal_file_with_password(input, output, secret, aad);
		else if (mode == "open" && format == "SKP1")
			ask::open_file_with_password(input, output, secret, aad);
		else if (verify && format == "SKP1")
			ask::verify_file_with_password(input, secret, aad);
		else
			return 2;
	}
	catch (const ask::error &e)
	{
		if (verify && e.code() == ask::error_code::invalid_packet)
			return 5;
		return e.code() == ask::error_code::authentication_failed ? 3 : 4;
	}
	return 0;
}
