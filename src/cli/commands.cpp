// SPDX-License-Identifier: MPL-2.0
#include "commands.hpp"
#include "secret_storage.hpp"

#include "anosecurekit/anosecurekit.hpp"

#include <algorithm>
#include <array>
#include <cerrno>
#include <charconv>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <memory>
#include <optional>
#include <span>
#include <stdexcept>
#include <streambuf>
#include <string>
#include <string_view>
#include <system_error>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <share.h>
#include <sys/stat.h>
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <signal.h>
#include <termios.h>
#include <unistd.h>
#ifdef __linux__
#include <linux/magic.h>
#include <linux/tty.h>
#include <sys/ioctl.h>
#include <sys/vfs.h>
#endif
#endif

namespace
{

using anosecurekit::cli::detail::secret_array;
using anosecurekit::cli::detail::secret_buffer;
using anosecurekit::cli::detail::wipe_secret;
using secret_key = secret_array<anosecurekit::key256{}.size()>;

void print_help()
{
	std::cout << "Usage:\n"
	          << "  anosecurekit version\n"
	          << "  anosecurekit --version\n"
	          << "  anosecurekit token <byte-size>\n"
	          << "  anosecurekit sha256 --text <text>\n"
	          << "  anosecurekit sha256 --file <path>\n"
	          << "  anosecurekit hmac-sha256 --key-hex <hex> --text <text>\n"
	          << "  anosecurekit hmac-sha256 --key-hex <hex> --file <path>\n"
	          << "  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-hex <hex> --out-size "
	             "<byte-size>\n"
	          << "  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-text <text> --out-size "
	             "<byte-size>\n"
	          << "  anosecurekit hex-encode --text <text>\n"
	          << "  anosecurekit hex-decode --text <hex>\n"
	          << "  anosecurekit base64url-encode --text <text>\n"
	          << "  anosecurekit base64url-decode --text <base64url>\n"
	          << "  anosecurekit keygen --out <path>\n"
	          << "  anosecurekit wrap-key (--key-hex <64-hex>|--key-file <path>) "
	             "(--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]\n"
	          << "  anosecurekit unwrap-key (--packet-hex <hex>|--packet-file <path>) "
	             "(--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]\n"
	          << "  anosecurekit encrypt (--text <text>|--in <path>) (--key-hex <64-hex>|--key-file <path>) "
	             "[--aad-text <text>|--aad-hex <hex>] [--out <path>]\n"
	          << "  anosecurekit decrypt (--packet-hex <hex>|--packet-file <path>) "
	             "(--key-hex <64-hex>|--key-file <path>) [--aad-text <text>|--aad-hex <hex>] [--out <path>]\n"
	          << "  anosecurekit seal-file --in <path|-> --out <path|-> --key-hex <64-hex> "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit open-file --in <path|-> --out <path|-> --key-hex <64-hex> "
	             "[--aad-text <text>|--aad-hex <hex>] [--verified-stdout]\n"
	          << "  anosecurekit seal-file --in <path|-> --out <path|-> --key-file <path> "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit open-file --in <path|-> --out <path|-> --key-file <path> "
	             "[--aad-text <text>|--aad-hex <hex>] [--verified-stdout]\n"
	          << "  anosecurekit verify-file --in <path|-> --key-hex <64-hex> "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit verify-file --in <path|-> --key-file <path> "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit seal-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt [--confirm-password]) "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit open-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) "
	             "[--aad-text <text>|--aad-hex <hex>] [--verified-stdout]\n"
	          << "  anosecurekit verify-file-password --in <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) "
	             "[--aad-text <text>|--aad-hex <hex>]\n"
	          << "  anosecurekit help [command]\n"
	          << "  anosecurekit help file-output\n";
}

std::string_view version_usage()
{
	return "Usage:\n  anosecurekit version\n  anosecurekit --version";
}

void print_version()
{
	std::cout << "anosecurekit " << anosecurekit::version() << '\n';
}

std::string_view token_usage()
{
	return "Usage:\n  anosecurekit token <byte-size>";
}

std::string_view sha256_usage()
{
	return "Usage:\n  anosecurekit sha256 --text <text>\n  anosecurekit sha256 --file <path>";
}

std::string_view hmac_sha256_usage()
{
	return "Usage:\n  anosecurekit hmac-sha256 --key-hex <hex> --text <text>\n  anosecurekit hmac-sha256 --key-hex "
	       "<hex> --file <path>";
}

std::string_view hkdf_sha256_usage()
{
	return "Usage:\n  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-hex <hex> --out-size "
	       "<byte-size>\n  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-text <text> --out-size "
	       "<byte-size>";
}

std::string_view hex_encode_usage()
{
	return "Usage:\n  anosecurekit hex-encode --text <text>";
}

std::string_view hex_decode_usage()
{
	return "Usage:\n  anosecurekit hex-decode --text <hex>";
}

std::string_view base64url_encode_usage()
{
	return "Usage:\n  anosecurekit base64url-encode --text <text>";
}

std::string_view base64url_decode_usage()
{
	return "Usage:\n  anosecurekit base64url-decode --text <base64url>";
}

std::string_view keygen_usage()
{
	return "Usage:\n  anosecurekit keygen --out <path>";
}

std::string_view wrap_key_usage()
{
	return "Usage:\n  anosecurekit wrap-key (--key-hex <64-hex>|--key-file <path>) "
	       "(--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]";
}

std::string_view unwrap_key_usage()
{
	return "Usage:\n  anosecurekit unwrap-key (--packet-hex <hex>|--packet-file <path>) "
	       "(--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]";
}

std::string_view packet_command_usage(std::string_view command)
{
	if (command == "encrypt")
	{
		return "Usage:\n  anosecurekit encrypt (--text <text>|--in <path>) (--key-hex <64-hex>|--key-file <path>) "
		       "[--aad-text <text>|--aad-hex <hex>] [--out <path>]";
	}
	return "Usage:\n  anosecurekit decrypt (--packet-hex <hex>|--packet-file <path>) "
	       "(--key-hex <64-hex>|--key-file <path>) [--aad-text <text>|--aad-hex <hex>] [--out <path>]";
}

std::string_view file_command_usage(std::string_view command)
{
	if (command == "seal-file")
	{
		return "Usage:\n  anosecurekit seal-file --in <path|-> --out <path|-> (--key-hex <64-hex>|--key-file <path>) "
		       "[--aad-text <text>|--aad-hex <hex>]";
	}
	if (command == "open-file")
	{
		return "Usage:\n  anosecurekit open-file --in <path|-> --out <path|-> (--key-hex <64-hex>|--key-file <path>) "
		       "[--aad-text <text>|--aad-hex <hex>] [--verified-stdout]";
	}
	return "Usage:\n  anosecurekit verify-file --in <path|-> (--key-hex <64-hex>|--key-file <path>) "
	       "[--aad-text <text>|--aad-hex <hex>]";
}

std::string_view password_file_command_usage(std::string_view command)
{
	if (command == "seal-file-password")
	{
		return "Usage:\n  anosecurekit seal-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt [--confirm-password]) "
		       "[--aad-text <text>|--aad-hex <hex>]";
	}
	if (command == "open-file-password")
	{
		return "Usage:\n  anosecurekit open-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) "
		       "[--aad-text <text>|--aad-hex <hex>] [--verified-stdout]";
	}
	return "Usage:\n  anosecurekit verify-file-password --in <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) "
	       "[--aad-text <text>|--aad-hex <hex>]";
}

bool print_command_help(std::string_view command)
{
	// When adding a command to run(), add its help topic here. Reuse the parser's
	// usage text so explicit help and argument errors describe the same syntax.
	if (command == "version")
	{
		std::cout << version_usage() << '\n';
		return true;
	}
	if (command == "token")
	{
		std::cout << token_usage() << '\n';
		return true;
	}
	if (command == "sha256")
	{
		std::cout << sha256_usage() << '\n';
		return true;
	}
	if (command == "hmac-sha256")
	{
		std::cout << hmac_sha256_usage() << '\n';
		return true;
	}
	if (command == "hkdf-sha256")
	{
		std::cout << hkdf_sha256_usage() << '\n';
		return true;
	}
	if (command == "hex-encode")
	{
		std::cout << hex_encode_usage() << '\n';
		return true;
	}
	if (command == "hex-decode")
	{
		std::cout << hex_decode_usage() << '\n';
		return true;
	}
	if (command == "base64url-encode")
	{
		std::cout << base64url_encode_usage() << '\n';
		return true;
	}
	if (command == "base64url-decode")
	{
		std::cout << base64url_decode_usage() << '\n';
		return true;
	}
	if (command == "keygen")
	{
		std::cout << keygen_usage() << '\n';
		return true;
	}
	if (command == "wrap-key")
	{
		std::cout << wrap_key_usage() << '\n';
		return true;
	}
	if (command == "unwrap-key")
	{
		std::cout << unwrap_key_usage() << '\n';
		return true;
	}
	if (command == "encrypt")
	{
		std::cout << packet_command_usage(command) << '\n';
		return true;
	}
	if (command == "decrypt")
	{
		std::cout << packet_command_usage(command) << '\n';
		return true;
	}
	if (command == "seal-file")
	{
		std::cout << file_command_usage(command) << '\n';
		return true;
	}
	if (command == "open-file")
	{
		std::cout << file_command_usage(command) << '\n';
		return true;
	}
	if (command == "verify-file")
	{
		std::cout << file_command_usage(command) << '\n';
		return true;
	}
	if (command == "seal-file-password")
	{
		std::cout << password_file_command_usage(command) << '\n';
		return true;
	}
	if (command == "open-file-password")
	{
		std::cout << password_file_command_usage(command) << '\n';
		return true;
	}
	if (command == "verify-file-password")
	{
		std::cout << password_file_command_usage(command) << '\n';
		return true;
	}
	// Leave stdout untouched on a miss. The caller reports the unsupported command.
	return false;
}

int fail(std::string_view message)
{
	std::cerr << message << '\n';
	return 1;
}

anosecurekit::bytes bytes_from_text(std::string_view text)
{
	anosecurekit::bytes bytes;
	bytes.reserve(text.size());
	for (const unsigned char ch : text)
	{
		bytes.push_back(static_cast<std::byte>(ch));
	}
	return bytes;
}

void complete_stdout()
{
	std::cout.flush();
	if (!std::cout)
	{
		throw std::runtime_error("failed to write stdout");
	}
}

void print_file_output_help()
{
	std::cout << R"(Restoring files with open-file and open-file-password

--out <path>
  Choose a new file in a private directory. The CLI refuses to overwrite
  an existing file and publishes the result only after authentication.
  If cleanup fails, the restored file may already exist. Check the
  destination before retrying. Use a new path if you need to retry.

--out -
  Plaintext may arrive before the entire file has been authenticated.
  Keep it private until both the CLI and the receiver succeed. Discard
  all staged output if either side fails or is cancelled.

--out - --verified-stdout
  Linux only. TMPDIR (default /tmp) must support O_TMPFILE and have room
  for the full plaintext. Authentication finishes before output begins,
  but delivery can still fail. Apply the same receiver checks as above.
  Windows rejects --verified-stdout. Use a new output file instead.
)";
	complete_stdout();
}

void write_bytes(const anosecurekit::bytes &bytes)
{
	for (const std::byte byte : bytes)
	{
		std::cout.put(static_cast<char>(std::to_integer<unsigned char>(byte)));
	}
	std::cout << '\n';
	complete_stdout();
}

bool is_arg(char *arg, std::string_view expected)
{
	return std::string_view(arg) == expected;
}

int hex_nibble(char ch)
{
	if (ch >= '0' && ch <= '9')
		return ch - '0';
	if (ch >= 'a' && ch <= 'f')
		return ch - 'a' + 10;
	if (ch >= 'A' && ch <= 'F')
		return ch - 'A' + 10;
	return -1;
}

void key_from_hex(std::string_view text, anosecurekit::key256 &key)
{
	if (text.size() != key.size() * 2)
		throw std::runtime_error("key must be 64 hex characters");

	for (std::size_t index = 0; index < key.size(); ++index)
	{
		const int high = hex_nibble(text[index * 2]);
		const int low = hex_nibble(text[index * 2 + 1]);
		if (high < 0 || low < 0)
			throw std::runtime_error("key must be 64 hex characters");
		key[index] = static_cast<std::byte>((high << 4) | low);
	}
}

std::string_view trim_ascii_whitespace(std::string_view text)
{
	const auto is_space = [](char ch) {
		return ch == ' ' || ch == '\t' || ch == '\n' || ch == '\r' || ch == '\f' || ch == '\v';
	};

	std::size_t first = 0;
	while (first < text.size() && is_space(text[first]))
	{
		++first;
	}

	std::size_t last = text.size();
	while (last > first && is_space(text[last - 1]))
	{
		--last;
	}

	return text.substr(first, last - first);
}

anosecurekit::bytes read_file(const std::filesystem::path &path)
{
	std::ifstream in(path, std::ios::binary);
	if (!in)
	{
		throw std::runtime_error("failed to open input file");
	}

	std::string data;
	try
	{
		data.assign(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
	}
	catch (const std::ios_base::failure &)
	{
		throw std::runtime_error("failed to read input file");
	}
	if (!in.good() && !in.eof())
	{
		throw std::runtime_error("failed to read input file");
	}

	anosecurekit::bytes bytes;
	bytes.reserve(data.size());
	for (const unsigned char ch : data)
	{
		bytes.push_back(static_cast<std::byte>(ch));
	}
	return bytes;
}

secret_buffer<> read_credential_file(const std::filesystem::path &path)
{
	std::ifstream in(path, std::ios::binary);
	if (!in)
		throw std::runtime_error("failed to open input file");

	secret_buffer<> bytes;
	try
	{
		for (auto it = std::istreambuf_iterator<char>(in), end = std::istreambuf_iterator<char>(); it != end; ++it)
			bytes.push_back(static_cast<std::byte>(static_cast<unsigned char>(*it)));
	}
	catch (const std::ios_base::failure &)
	{
		throw std::runtime_error("failed to read input file");
	}
	if (!in.good() && !in.eof())
		throw std::runtime_error("failed to read input file");
	return bytes;
}

secret_buffer<> password_from_file(const std::filesystem::path &path)
{
	auto password = read_credential_file(path);
	if (password.empty())
		throw std::runtime_error("password must not be empty");
	return password;
}

void key_from_file(const std::filesystem::path &path, anosecurekit::key256 &key)
{
	const auto storage = read_credential_file(path);
	const auto bytes = storage.bytes();
	const auto text = bytes.empty()
	                      ? std::string_view{}
	                      : std::string_view(reinterpret_cast<const char *>(bytes.data()), bytes.size());
	key_from_hex(trim_ascii_whitespace(text), key);
}

struct arguments
{
	char **text;
	wchar_t **native;

	char *operator[](int index) const
	{
		return text[index];
	}

	std::filesystem::path path(int index) const
	{
#ifdef _WIN32
		if (native != nullptr)
			return std::filesystem::path(native[index]);
#endif
		return std::filesystem::path(text[index]);
	}
};

void key_from_option(std::string_view option, arguments argv, int index, anosecurekit::key256 &key)
{
	if (option == "--key-hex" || option == "--wrapping-key-hex")
		key_from_hex(argv[index], key);
	else
		key_from_file(argv.path(index), key);
}

anosecurekit::bytes aad_from_option(std::string_view option, std::string_view value)
{
	if (option == "--aad-text")
	{
		return bytes_from_text(value);
	}
	if (option == "--aad-hex")
	{
		return anosecurekit::hex_decode(value);
	}

	throw std::runtime_error("unsupported command");
}

struct file_command_options
{
	std::filesystem::path input;
	std::filesystem::path output;
	secret_key key;
	anosecurekit::bytes aad;
	bool has_input = false;
	bool has_output = false;
	bool has_key = false;
	bool has_aad = false;
	bool input_is_stdin = false;
	bool output_is_stdout = false;
	bool verified_stdout = false;
};

#ifdef __linux__
class ignore_broken_pipe
{
public:
	explicit ignore_broken_pipe(const char *error)
	{
		struct sigaction action{};
		action.sa_handler = SIG_IGN;
		if (::sigemptyset(&action.sa_mask) == -1 || ::sigaction(SIGPIPE, &action, &previous_) == -1)
		{
			throw std::runtime_error(error);
		}
	}

	~ignore_broken_pipe()
	{
		(void)::sigaction(SIGPIPE, &previous_, nullptr);
	}

private:
	struct sigaction previous_{};
};

#endif

// Only confirmation uses the qualified two-stage input profiles. Check
// before changing the terminal, flushing its input or prompting the user.
#ifdef _WIN32
bool confirmation_supported(HANDLE input, DWORD mode, UINT page)
{
	constexpr DWORD ordinary = ENABLE_ECHO_INPUT | ENABLE_LINE_INPUT | ENABLE_PROCESSED_INPUT;
	DWORD events = 0;
	return (mode & ordinary) == ordinary && !(mode & ENABLE_VIRTUAL_TERMINAL_INPUT) &&
	       (page == 437 || page == 949 || page == 1252 || page == CP_UTF8) &&
	       GetFileType(input) == FILE_TYPE_CHAR && GetNumberOfConsoleInputEvents(input, &events);
}
#elif defined(__linux__)
bool confirmation_supported(const termios &mode)
{
	struct statfs fs{};
	int discipline = -1;
	const int flags = fcntl(STDIN_FILENO, F_GETFL);
	return (mode.c_lflag & ICANON) && flags >= 0 && !(flags & O_NONBLOCK) &&
	       fstatfs(STDIN_FILENO, &fs) == 0 && fs.f_type == DEVPTS_SUPER_MAGIC &&
	       ioctl(STDIN_FILENO, TIOCGETD, &discipline) == 0 && discipline == N_TTY;
}
#else
bool confirmation_supported(const termios &)
{
	return false;
}
#endif

// Restore terminal modes on every normal return and exception, including cancellation.
// External termination (SIGKILL, console closure) cannot be recovered here.
class password_terminal
{
public:
	explicit password_terminal(bool confirm) : confirm_(confirm)
	{
#ifdef _WIN32
		handle_ = GetStdHandle(STD_INPUT_HANDLE);
		if (!GetConsoleMode(handle_, &saved_))
			throw std::runtime_error("password prompt requires a terminal");
		if (confirm_)
		{
			page_ = GetConsoleCP();
			if (!confirmation_supported(handle_, saved_, page_))
				throw std::runtime_error("password confirmation requires a supported terminal");
		}
		if (!SetConsoleMode(handle_, saved_ & ~(ENABLE_ECHO_INPUT | ENABLE_LINE_INPUT | ENABLE_PROCESSED_INPUT)))
			throw std::runtime_error("password terminal setup failed");
#else
		if (!isatty(STDIN_FILENO) || tcgetattr(STDIN_FILENO, &saved_) != 0)
			throw std::runtime_error("password prompt requires a terminal");
		if (confirm_ && !confirmation_supported(saved_))
			throw std::runtime_error("password confirmation requires a supported terminal");
		auto mode = saved_;
		mode.c_lflag &= static_cast<tcflag_t>(~(ECHO | ECHONL | ICANON | ISIG));
		mode.c_iflag &= static_cast<tcflag_t>(~(ICRNL | INLCR | IGNCR | ISTRIP | IXON | IXOFF | PARMRK));
		mode.c_cc[VMIN] = 1;
		mode.c_cc[VTIME] = 0;
		if (tcsetattr(STDIN_FILENO, TCSAFLUSH, &mode) != 0)
			throw std::runtime_error("password terminal setup failed");
#endif
	}
	password_terminal(const password_terminal &) = delete;
	password_terminal &operator=(const password_terminal &) = delete;
	~password_terminal()
	{
		restore();
	}
	bool discard_input() const noexcept
	{
#ifdef _WIN32
		return FlushConsoleInputBuffer(handle_) != 0;
#else
		return tcflush(STDIN_FILENO, TCIFLUSH) == 0;
#endif
	}
	bool restore() noexcept
	{
		if (restored_)
			return true;
		// Even when queue cleanup fails we must still attempt mode restoration.
		const bool cleared = !confirm_ || discard_input();
#ifdef _WIN32
		restored_ = SetConsoleMode(handle_, saved_) != 0;
#else
		restored_ = tcsetattr(STDIN_FILENO, TCSAFLUSH, &saved_) == 0;
#endif
		return restored_ && cleared;
	}
	// Legacy single entry keeps its byte reader. For confirmation, consume a
	// complete Unicode scalar and reject lossy code-page conversions.
	std::size_t read_input(std::span<std::byte, 4> bytes)
	{
		auto &value = bytes.front();
#ifdef _WIN32
		DWORD count = 0;
		if (!confirm_)
		{
			if (!ReadConsoleA(handle_, &value, 1, &count, nullptr) || count != 1)
				throw std::runtime_error("password input failed");
			return 1;
		}
		struct sensitive_text
		{
			wchar_t input[2]{};
			wchar_t decoded[2]{};
			~sensitive_text()
			{
				wipe_secret(std::as_writable_bytes(std::span(input)));
				wipe_secret(std::as_writable_bytes(std::span(decoded)));
			}
		} text;
		if (!ReadConsoleW(handle_, text.input, 1, &count, nullptr) || count != 1)
			throw std::runtime_error("password input failed");
		const int units = IS_HIGH_SURROGATE(text.input[0]) ? 2 : 1;
		if (units == 2 && (!ReadConsoleW(handle_, text.input + 1, 1, &count, nullptr) || count != 1 ||
		                      !IS_LOW_SURROGATE(text.input[1])))
			throw std::runtime_error("password input failed");
		if (IS_LOW_SURROGATE(text.input[0]) || GetConsoleCP() != page_)
			throw std::runtime_error("password input failed");
		const bool utf8 = page_ == CP_UTF8;
		BOOL substituted = FALSE;
		auto *encoded = reinterpret_cast<char *>(bytes.data());
		const int size = WideCharToMultiByte(page_, utf8 ? WC_ERR_INVALID_CHARS : WC_NO_BEST_FIT_CHARS,
		    text.input, units, encoded, static_cast<int>(bytes.size()), nullptr, utf8 ? nullptr : &substituted);
		if (size <= 0 || substituted ||
		    MultiByteToWideChar(page_, MB_ERR_INVALID_CHARS, encoded, size, text.decoded, 2) != units ||
		    !std::equal(text.input, text.input + units, text.decoded))
			throw std::runtime_error("password cannot be represented in the console code page");
		return static_cast<std::size_t>(size);
#else
		if (::read(STDIN_FILENO, &value, 1) != 1)
			throw std::runtime_error("password input failed");
		return 1;
#endif
	}

private:
	const bool confirm_;
	bool restored_ = false;
#ifdef _WIN32
	HANDLE handle_;
	DWORD saved_ = 0;
	UINT page_ = 0;
#else
	termios saved_{};
#endif
};

secret_buffer<> read_password_entry(password_terminal &terminal)
{
	constexpr std::size_t prompt_limit = 4096;
	secret_buffer<> password;
	password.reserve(prompt_limit);
	// A backspace removes a whole encoded character on the wide input path.
	secret_buffer<> widths;
	widths.reserve(prompt_limit);
	for (;;)
	{
		secret_array<4> input;
		auto &value = input.bytes().front();
		const auto size = terminal.read_input(input.bytes());
		if (value == std::byte{3} || value == std::byte{4} || value == std::byte{26})
			throw std::runtime_error("password input cancelled");
		if (value == std::byte{'\r'} || value == std::byte{'\n'})
			break;
		if (value == std::byte{8} || value == std::byte{127})
		{
			if (!widths.empty())
			{
				const auto width = std::to_integer<unsigned>(widths.bytes().back());
				widths.pop_back();
				for (unsigned i = 0; i < width; ++i)
					password.pop_back();
			}
			continue;
		}
		if (size > prompt_limit - password.size())
			throw std::runtime_error("password input too long");
		password.append(std::span(input.bytes()).first(size));
		widths.push_back(static_cast<std::byte>(size));
	}
	return password;
}

// On Windows check the native write, including a short write or a closed
// stderr pipe. Never read another credential after a failed prompt.
void write_confirmation_prompt(std::string_view text)
{
#ifdef _WIN32
	DWORD written = 0;
	if (!WriteFile(GetStdHandle(STD_ERROR_HANDLE), text.data(), static_cast<DWORD>(text.size()), &written, nullptr) ||
	    written != text.size())
		throw std::runtime_error("password prompt failed");
#else
	if (!(std::cerr << text << std::flush))
		throw std::runtime_error("password prompt failed");
#endif
}

#ifdef _WIN32
constexpr char prompt_newline[] = "\r\n";
#else
constexpr char prompt_newline[] = "\n";
#endif

secret_buffer<> password_from_prompt(bool confirm)
{
#ifdef __linux__
	// A closed prompt pipe must unwind the terminal owner instead of killing the CLI.
	std::optional<ignore_broken_pipe> guard;
	if (confirm)
		guard.emplace("password prompt setup failed");
#endif
	password_terminal terminal(confirm);
	if (confirm)
		write_confirmation_prompt("Password: ");
	else
		std::cerr << "Password: " << std::flush;
	auto password = read_password_entry(terminal);
	if (confirm && !password.empty())
	{
		if (!terminal.discard_input())
			throw std::runtime_error("password input reset failed");
		write_confirmation_prompt(prompt_newline);
		write_confirmation_prompt("Confirm password: ");
		const auto repeated = read_password_entry(terminal);
		if (repeated.empty())
			throw std::runtime_error("password must not be empty");
		if (!anosecurekit::constant_time_equal(password.bytes(), repeated.bytes()))
			throw std::runtime_error("passwords do not match");
	}
	if (!terminal.restore())
		throw std::runtime_error("password terminal restore failed");
	if (confirm)
		write_confirmation_prompt(prompt_newline);
	else
		std::cerr << '\n';
	if (password.empty())
		throw std::runtime_error("password must not be empty");
	return password;
}

secret_buffer<> password_from_descriptor(std::string_view value, bool input_is_stdin)
{
	int descriptor = -1;
	const auto result = std::from_chars(value.data(), value.data() + value.size(), descriptor);
	if (result.ec != std::errc{} || result.ptr != value.data() + value.size() || descriptor < 0)
		throw std::runtime_error("invalid password descriptor");
	if (descriptor == 0 && input_is_stdin)
		throw std::runtime_error("conflicting stdin sources");
#ifdef _WIN32
	throw std::runtime_error("password descriptors are unsupported on this platform");
#else
	if (isatty(descriptor))
		throw std::runtime_error("password descriptor must not be a terminal");
	// Borrowed descriptor: consume to EOF, never close or change flags.
	secret_buffer<> password;
	secret_array<4096> scratch;
	auto &buffer = scratch.bytes();
	for (;;)
	{
		const auto count = ::read(descriptor, buffer.data(), buffer.size());
		if (count < 0)
		{
			if (errno == EINTR)
				continue;
			throw std::runtime_error("password input failed");
		}
		if (count == 0)
			break;
		auto chunk = std::span(buffer).first(static_cast<std::size_t>(count));
		password.append(chunk);
		wipe_secret(chunk);
	}
	if (password.empty())
		throw std::runtime_error("password must not be empty");
	return password;
#endif
}

struct password_file_command_options
{
	std::filesystem::path input;
	std::filesystem::path output;
	secret_buffer<> password;
	anosecurekit::bytes aad;
	bool has_input = false;
	bool has_output = false;
	bool has_password = false;
	bool has_aad = false;
	bool input_is_stdin = false;
	bool output_is_stdout = false;
	bool verified_stdout = false;
};

struct wrap_key_options
{
	secret_key key;
	secret_key wrapping_key;
	std::filesystem::path output;
	bool has_key = false;
	bool has_wrapping_key = false;
	bool has_output = false;
};

struct unwrap_key_options
{
	anosecurekit::bytes packet;
	secret_key wrapping_key;
	std::filesystem::path output;
	bool has_packet = false;
	bool has_wrapping_key = false;
	bool has_output = false;
};

struct encrypt_options
{
	anosecurekit::bytes plaintext;
	secret_key key;
	anosecurekit::bytes aad;
	std::filesystem::path output;
	bool has_plaintext = false;
	bool has_key = false;
	bool has_aad = false;
	bool has_output = false;
};

struct decrypt_options
{
	anosecurekit::bytes packet;
	secret_key key;
	anosecurekit::bytes aad;
	std::filesystem::path output;
	bool has_packet = false;
	bool has_key = false;
	bool has_aad = false;
	bool has_output = false;
};

void reject_duplicate(bool already_set, std::string_view option)
{
	if (already_set)
	{
		throw std::runtime_error(std::string("duplicate option: ") + std::string(option));
	}
}

bool is_standard_stream_marker(const std::filesystem::path &value)
{
	return value == "-";
}

void parse_verified_stdout(bool &enabled, bool is_open_command)
{
	if (!is_open_command)
	{
		throw std::runtime_error("--verified-stdout requires a file open command");
	}
	reject_duplicate(enabled, "--verified-stdout");
	enabled = true;
}

// Only value-taking options advance the cursor again. Preserve the original
// argument index for native paths and deferred password input.
int take_file_value_index(int &next, int argc, std::string_view missing_value_error)
{
	if (next >= argc)
		throw std::runtime_error(std::string(missing_value_error));
	return next++;
}

file_command_options parse_file_command_options(int argc, arguments argv)
{
	const std::string_view command = argv[1];
	const bool requires_output = command != "verify-file";
	if (argc < (requires_output ? 8 : 6))
	{
		throw std::runtime_error(std::string(file_command_usage(argv[1])));
	}

	file_command_options options;
	int next = 2;
	while (next < argc)
	{
		const std::string_view option = argv[next++];
		if (option == "--verified-stdout")
		{
			parse_verified_stdout(options.verified_stdout, command == "open-file");
			continue;
		}
		const int index = take_file_value_index(next, argc, file_command_usage(command));
		const std::string_view value = argv[index];

		if (option == "--in")
		{
			reject_duplicate(options.has_input, option);
			options.input = argv.path(index);
			options.input_is_stdin = is_standard_stream_marker(options.input);
			options.has_input = true;
		}
		else if (option == "--out")
		{
			if (!requires_output)
			{
				throw std::runtime_error("unsupported file option: --out");
			}
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index);
			options.output_is_stdout = is_standard_stream_marker(options.output);
			options.has_output = true;
		}
		else if (option == "--key-hex" || option == "--key-file")
		{
			if (options.has_key)
			{
				throw std::runtime_error("conflicting key options");
			}
			key_from_option(option, argv, index, options.key.bytes());
			options.has_key = true;
		}
		else if (option == "--aad-text" || option == "--aad-hex")
		{
			if (options.has_aad)
			{
				throw std::runtime_error("conflicting AAD options");
			}
			options.aad = aad_from_option(option, value);
			options.has_aad = true;
		}
		else
		{
			throw std::runtime_error("unsupported file option");
		}
	}

	if (options.verified_stdout && !options.output_is_stdout)
	{
		throw std::runtime_error("--verified-stdout requires --out -");
	}

	if (!options.has_input || (requires_output && !options.has_output) || !options.has_key)
	{
		throw std::runtime_error(std::string(file_command_usage(argv[1])));
	}

	return options;
}

password_file_command_options parse_password_file_command_options(int argc, arguments argv)
{
	const std::string_view command = argv[1];
	const bool requires_output = command != "verify-file-password";
	if (argc < 2)
	{
		throw std::runtime_error(std::string(password_file_command_usage(argv[1])));
	}

	password_file_command_options options;
	bool confirm = false;
	// Record the option and its value index without reading a password during parsing.
	// A file needs the original native path, while a descriptor uses the text argument.
	std::string_view source;
	int source_index = 0;
	int next = 2;
	while (next < argc)
	{
		const std::string_view option = argv[next++];
		if (option == "--verified-stdout")
		{
			parse_verified_stdout(options.verified_stdout, command == "open-file-password");
			continue;
		}
		if (option == "--confirm-password")
		{
			if (confirm)
				throw std::runtime_error("invalid --confirm-password combination");
			confirm = true;
			continue;
		}
		if (option == "--password-prompt")
		{
			if (options.has_password)
				throw std::runtime_error("conflicting password sources");
			source = option;
			options.has_password = true;
			continue;
		}
		const int index = take_file_value_index(next, argc, "missing option value");
		const std::string_view value = argv[index];

		if (option == "--in")
		{
			reject_duplicate(options.has_input, option);
			options.input = argv.path(index);
			options.input_is_stdin = is_standard_stream_marker(options.input);
			options.has_input = true;
		}
		else if (option == "--out")
		{
			if (!requires_output)
			{
				throw std::runtime_error("unsupported password file option");
			}
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index);
			options.output_is_stdout = is_standard_stream_marker(options.output);
			options.has_output = true;
		}
		else if (option == "--password-file" || option == "--password-fd")
		{
			if (options.has_password)
				throw std::runtime_error("conflicting password sources");
			source = option;
			source_index = index;
			options.has_password = true;
		}
		else if (option == "--aad-text" || option == "--aad-hex")
		{
			if (options.has_aad)
			{
				throw std::runtime_error("conflicting AAD options");
			}
			options.aad = aad_from_option(option, value);
			options.has_aad = true;
		}
		else
		{
			throw std::runtime_error("unsupported password file option");
		}
	}

	if (options.verified_stdout && !options.output_is_stdout)
	{
		throw std::runtime_error("--verified-stdout requires --out -");
	}

	if (!options.has_input || (requires_output && !options.has_output) || !options.has_password)
	{
		throw std::runtime_error(std::string(password_file_command_usage(argv[1])));
	}

	// Confirmation requires an interactive seal. Standard input cannot also carry file data.
	if (confirm)
	{
		if (command != "seal-file-password" || source != "--password-prompt" || options.input_is_stdin)
			throw std::runtime_error("invalid --confirm-password combination");
	}

	// Read only the selected source after validating the command. The prompt has no value
	// argument, so only the file and descriptor branches may use source_index.
	if (source == "--password-prompt")
	{
		if (options.input_is_stdin)
			throw std::runtime_error("conflicting stdin sources");
		options.password = password_from_prompt(confirm);
	}
	else if (source == "--password-fd")
		options.password = password_from_descriptor(argv[source_index], options.input_is_stdin);
	else
		options.password = password_from_file(argv.path(source_index));
	return options;
}

void ensure_output_file_does_not_exist(const std::filesystem::path &path)
{
	if (std::filesystem::exists(path))
	{
		throw std::runtime_error("Output file already exists");
	}
}

template <typename Writer>
void write_new_output_file(const std::filesystem::path &path, Writer writer);

void write_binary_file(const std::filesystem::path &path, std::span<const std::byte> bytes)
{
	write_new_output_file(path, [&](std::ostream &out) {
		out.write(reinterpret_cast<const char *>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
	});
}

void write_key_file(const std::filesystem::path &path, const anosecurekit::key256 &key)
{
	write_new_output_file(path, [&](std::ostream &out) {
		out << anosecurekit::hex_encode(key) << '\n';
	});
}

void write_generated_key(const std::filesystem::path &path)
{
	write_key_file(path, anosecurekit::generate_key());
}

void set_standard_stream_binary(int descriptor)
{
#ifdef _WIN32
	if (_setmode(descriptor, _O_BINARY) == -1)
	{
		throw std::runtime_error("failed to set standard stream binary mode");
	}
#else
	(void)descriptor;
#endif
}

void set_stdin_binary()
{
#ifdef _WIN32
	set_standard_stream_binary(_fileno(stdin));
#else
	set_standard_stream_binary(0);
#endif
}

void set_stdout_binary()
{
#ifdef _WIN32
	set_standard_stream_binary(_fileno(stdout));
#else
	set_standard_stream_binary(1);
#endif
}

std::ifstream open_cli_input_file(const std::filesystem::path &path)
{
	std::ifstream input(path, std::ios::binary);
	if (!input)
	{
		throw std::runtime_error("failed to open input file");
	}
	return input;
}

std::filesystem::path temporary_output_path_for(const std::filesystem::path &output)
{
	constexpr std::array<char, 16> hex_digits{
	    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f'};
	const anosecurekit::bytes token = anosecurekit::random_bytes(16);
	std::string suffix;
	suffix.reserve(45);
	suffix += ".anosecurekit.";
	for (const std::byte value : token)
	{
		const auto byte_value = static_cast<unsigned char>(value);
		suffix.push_back(hex_digits[(byte_value >> 4) & 0x0f]);
		suffix.push_back(hex_digits[byte_value & 0x0f]);
	}
	suffix += ".tmp";
	std::filesystem::path temp_path = output;
	temp_path += suffix;
	return temp_path;
}

void remove_file_quietly(const std::filesystem::path &path)
{
	std::error_code ec;
	(void)std::filesystem::remove(path, ec);
}

enum class exclusive_open_result
{
	opened,
	already_exists,
	failed,
};

exclusive_open_result try_open_cli_output_exclusive(const std::filesystem::path &path, int &descriptor)
{
#ifdef _WIN32
	descriptor = -1;
	const errno_t result = _wsopen_s(
	    &descriptor,
	    path.c_str(),
	    _O_WRONLY | _O_CREAT | _O_EXCL | _O_BINARY | _O_NOINHERIT,
	    _SH_DENYNO,
	    _S_IREAD | _S_IWRITE);
	if (result == EEXIST)
	{
		return exclusive_open_result::already_exists;
	}
	return result == 0 ? exclusive_open_result::opened : exclusive_open_result::failed;
#else
	int flags = O_WRONLY | O_CREAT | O_EXCL;
#ifdef O_CLOEXEC
	flags |= O_CLOEXEC;
#endif
	descriptor = ::open(path.c_str(), flags, 0600);
	if (descriptor == -1)
	{
		return errno == EEXIST ? exclusive_open_result::already_exists : exclusive_open_result::failed;
	}
	return exclusive_open_result::opened;
#endif
}

#ifndef _WIN32
ssize_t write_retrying_interrupts(int descriptor, const char *data, std::size_t size)
{
	ssize_t written;
	do
	{
		written = ::write(descriptor, data, size);
	} while (written == -1 && errno == EINTR);
	return written;
}
#endif

class exclusive_output_stream_buffer final : public std::streambuf
{
public:
	explicit exclusive_output_stream_buffer(int descriptor)
	    : descriptor_(descriptor)
	{
	}

	exclusive_output_stream_buffer(const exclusive_output_stream_buffer &) = delete;
	exclusive_output_stream_buffer &operator=(const exclusive_output_stream_buffer &) = delete;

	~exclusive_output_stream_buffer() override
	{
		close_quietly();
	}

	bool close()
	{
		if (descriptor_ == -1)
		{
			return true;
		}

		const int descriptor = descriptor_;
		descriptor_ = -1;
#ifdef _WIN32
		return _close(descriptor) == 0;
#else
		return ::close(descriptor) == 0;
#endif
	}

protected:
	std::streamsize xsputn(const char *data, std::streamsize count) override
	{
		std::streamsize total = 0;
		while (total < count)
		{
			const std::streamsize remaining = count - total;
#ifdef _WIN32
			const auto chunk = static_cast<unsigned int>(std::min<std::streamsize>(
			    remaining, static_cast<std::streamsize>(std::numeric_limits<int>::max())));
			const int written = _write(descriptor_, data + total, chunk);
			if (written <= 0)
			{
				break;
			}
#else
			const auto chunk = static_cast<std::size_t>(std::min<std::streamsize>(
			    remaining, static_cast<std::streamsize>(std::numeric_limits<ssize_t>::max())));
			const ssize_t written = write_retrying_interrupts(descriptor_, data + total, chunk);
			if (written <= 0)
			{
				break;
			}
#endif
			total += static_cast<std::streamsize>(written);
		}
		return total;
	}

	int_type overflow(int_type ch) override
	{
		if (traits_type::eq_int_type(ch, traits_type::eof()))
		{
			return traits_type::not_eof(ch);
		}

		const char value = traits_type::to_char_type(ch);
		return xsputn(&value, 1) == 1 ? ch : traits_type::eof();
	}

	int sync() override
	{
#ifdef _WIN32
		return _commit(descriptor_) == 0 ? 0 : -1;
#else
		return ::fsync(descriptor_) == 0 ? 0 : -1;
#endif
	}

private:
	void close_quietly() noexcept
	{
		if (descriptor_ == -1)
		{
			return;
		}
#ifdef _WIN32
		(void)_close(descriptor_);
#else
		(void)::close(descriptor_);
#endif
		descriptor_ = -1;
	}

	int descriptor_ = -1;
};

class exclusive_output_stream final : public std::ostream
{
public:
	explicit exclusive_output_stream(int descriptor)
	    : std::ostream(nullptr), buffer_(descriptor)
	{
		rdbuf(&buffer_);
	}

	bool close()
	{
		flush();
		const bool stream_ok = static_cast<bool>(*this);
		return buffer_.close() && stream_ok;
	}

private:
	exclusive_output_stream_buffer buffer_;
};

std::unique_ptr<exclusive_output_stream> open_cli_output_file(
    const std::filesystem::path &output, std::filesystem::path &temp_path)
{
	constexpr int kMaxAttempts = 32;
	for (int attempt = 0; attempt < kMaxAttempts; ++attempt)
	{
		temp_path = temporary_output_path_for(output);
		int descriptor = -1;
		const exclusive_open_result result = try_open_cli_output_exclusive(temp_path, descriptor);
		if (result == exclusive_open_result::already_exists)
		{
			continue;
		}
		if (result == exclusive_open_result::opened)
		{
			try
			{
				return std::make_unique<exclusive_output_stream>(descriptor);
			}
			catch (...)
			{
#ifdef _WIN32
				(void)_close(descriptor);
#else
				(void)::close(descriptor);
#endif
				throw;
			}
		}
		break;
	}
	throw std::runtime_error("failed to open output file");
}

void commit_output_file(const std::filesystem::path &temp_path, const std::filesystem::path &output)
{
	std::error_code ec;
	std::filesystem::create_hard_link(temp_path, output, ec);
	if (!ec)
	{
		(void)std::filesystem::remove(temp_path, ec);
		if (ec)
		{
			throw std::runtime_error("output file created but temporary file cleanup failed");
		}
		return;
	}
	std::error_code exists_ec;
	if (std::filesystem::exists(output, exists_ec))
	{
		throw std::runtime_error("Output file already exists");
	}
	throw std::runtime_error("failed to write output file");
}

template <typename Writer>
void write_new_output_file(const std::filesystem::path &path, Writer writer)
{
	ensure_output_file_does_not_exist(path);

	std::unique_ptr<exclusive_output_stream> out;
	std::filesystem::path temp_path;
	try
	{
		out = open_cli_output_file(path, temp_path);
		writer(*out);
		if (!*out)
		{
			throw std::runtime_error("failed to write output file");
		}
		if (!out->close())
		{
			throw std::runtime_error("failed to write output file");
		}
		out.reset();
		commit_output_file(temp_path, path);
	}
	catch (...)
	{
		out.reset();
		if (!temp_path.empty())
		{
			remove_file_quietly(temp_path);
		}
		throw;
	}
}

#if defined(__linux__) && defined(O_TMPFILE)
void copy_staged_plaintext_to_stdout(int descriptor)
{
	const ignore_broken_pipe ignore_signal("failed to configure verified stdout");
	std::array<char, 64 * 1024> buffer;
	for (;;)
	{
		const ssize_t count = ::read(descriptor, buffer.data(), buffer.size());
		if (count == 0)
		{
			return;
		}
		if (count == -1)
		{
			if (errno == EINTR)
			{
				continue;
			}
			throw std::runtime_error("failed to read verified stdout staging file");
		}
		for (ssize_t offset = 0; offset < count;)
		{
			const ssize_t written = write_retrying_interrupts(
			    STDOUT_FILENO, buffer.data() + offset, static_cast<std::size_t>(count - offset));
			if (written <= 0)
			{
				throw std::runtime_error("failed to write stdout");
			}
			offset += written;
		}
	}
}

template <typename Operation>
void run_verified_stdout(std::istream &input, Operation operation)
{
	const char *temp_dir = std::getenv("TMPDIR");
	std::string directory = temp_dir && *temp_dir ? temp_dir : "/tmp";
	// A trailing slash would make Linux follow a final directory symlink.
	const auto last_component = directory.find_last_not_of('/');
	directory.resize(last_component == std::string::npos ? 1 : last_component + 1);
	// O_EXCL with O_TMPFILE prevents linking the inode into the filesystem.
	const int descriptor = ::open(directory.c_str(), O_TMPFILE | O_EXCL | O_RDWR | O_CLOEXEC | O_NOFOLLOW, 0600);
	if (descriptor == -1)
	{
		throw std::runtime_error("failed to create verified stdout staging file");
	}

	exclusive_output_stream_buffer stage(descriptor);
	std::ostream output(&stage);
	operation(input, output);
	// The stdio-backed cin can report a failed read as EOF. Verify that
	// the trailing-data check actually reached the end of stdin.
	if (&input == &std::cin && std::ferror(stdin))
	{
		throw std::runtime_error("failed to read input file");
	}

	// The open operation returned only after authenticating the final record
	// and checking for trailing data. Check staging before releasing anything.
	output.flush();
	if (!output || ::lseek(descriptor, 0, SEEK_SET) == -1)
	{
		throw std::runtime_error("failed to prepare verified stdout staging file");
	}
	copy_staged_plaintext_to_stdout(descriptor);
	if (!stage.close())
	{
		throw std::runtime_error("failed to close verified stdout staging file");
	}
}
#endif

template <typename Options, typename Operation>
void run_streaming_file_command(const Options &options, Operation operation)
{
#if defined(__linux__) && defined(O_TMPFILE)
	// Test stdout before opening any file that could reuse a closed descriptor.
	if (options.verified_stdout && ::fcntl(STDOUT_FILENO, F_GETFD) == -1)
	{
		throw std::runtime_error("failed to write stdout");
	}
#else
	if (options.verified_stdout)
	{
		throw std::runtime_error("verified stdout staging is unsupported on this platform");
	}
#endif
	if (options.input_is_stdin)
	{
		set_stdin_binary();
	}
	if (options.output_is_stdout)
	{
		set_stdout_binary();
	}

	std::ifstream input_file;
	std::unique_ptr<exclusive_output_stream> output_file;
	std::filesystem::path temp_path;
	bool uses_temp_output = false;

	try
	{
		std::istream *input = &std::cin;
		if (!options.input_is_stdin)
		{
			input_file = open_cli_input_file(options.input);
			input = &input_file;
		}

#if defined(__linux__) && defined(O_TMPFILE)
		if (options.verified_stdout)
		{
			run_verified_stdout(*input, operation);
			return;
		}
#endif

		std::ostream *output = &std::cout;
		if (!options.output_is_stdout)
		{
			ensure_output_file_does_not_exist(options.output);
			output_file = open_cli_output_file(options.output, temp_path);
			uses_temp_output = true;
			output = output_file.get();
		}

		operation(*input, *output);

		if (options.output_is_stdout)
		{
			std::cout.flush();
			if (!std::cout)
			{
				throw std::runtime_error("failed to write output file");
			}
			return;
		}

		if (!output_file->close())
		{
			throw std::runtime_error("failed to write output file");
		}
		output_file.reset();
		commit_output_file(temp_path, options.output);
		uses_temp_output = false;
	}
	catch (...)
	{
		output_file.reset();
		if (uses_temp_output)
		{
			remove_file_quietly(temp_path);
		}
		throw;
	}
}

template <typename Options, typename Operation>
void run_verify_file_command(const Options &options, Operation operation)
{
	if (options.input_is_stdin)
	{
		set_stdin_binary();
	}

	std::ifstream input_file;
	std::istream *input = &std::cin;
	if (!options.input_is_stdin)
	{
		input_file = open_cli_input_file(options.input);
		input = &input_file;
	}

	operation(*input);
}

wrap_key_options parse_wrap_key_options(int argc, arguments argv)
{
	if (argc < 6 || ((argc - 2) % 2) != 0)
	{
		throw std::runtime_error(std::string(wrap_key_usage()));
	}

	wrap_key_options options;
	for (int index = 2; index < argc; index += 2)
	{
		const std::string_view option = argv[index];

		if (option == "--key-hex" || option == "--key-file")
		{
			if (options.has_key)
			{
				throw std::runtime_error("conflicting key options");
			}
			key_from_option(option, argv, index + 1, options.key.bytes());
			options.has_key = true;
		}
		else if (option == "--wrapping-key-hex" || option == "--wrapping-key-file")
		{
			if (options.has_wrapping_key)
			{
				throw std::runtime_error("conflicting wrapping key options");
			}
			key_from_option(option, argv, index + 1, options.wrapping_key.bytes());
			options.has_wrapping_key = true;
		}
		else if (option == "--out")
		{
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index + 1);
			options.has_output = true;
		}
		else
		{
			throw std::runtime_error("unsupported key wrapping option");
		}
	}

	if (!options.has_key || !options.has_wrapping_key)
	{
		throw std::runtime_error(std::string(wrap_key_usage()));
	}

	return options;
}

unwrap_key_options parse_unwrap_key_options(int argc, arguments argv)
{
	if (argc < 6 || ((argc - 2) % 2) != 0)
	{
		throw std::runtime_error(std::string(unwrap_key_usage()));
	}

	unwrap_key_options options;
	for (int index = 2; index < argc; index += 2)
	{
		const std::string_view option = argv[index];
		const std::string_view value = argv[index + 1];

		if (option == "--packet-hex" || option == "--packet-file")
		{
			if (options.has_packet)
			{
				throw std::runtime_error("conflicting packet options");
			}
			options.packet = option == "--packet-hex" ? anosecurekit::hex_decode(value) : read_file(argv.path(index + 1));
			options.has_packet = true;
		}
		else if (option == "--wrapping-key-hex" || option == "--wrapping-key-file")
		{
			if (options.has_wrapping_key)
			{
				throw std::runtime_error("conflicting wrapping key options");
			}
			key_from_option(option, argv, index + 1, options.wrapping_key.bytes());
			options.has_wrapping_key = true;
		}
		else if (option == "--out")
		{
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index + 1);
			options.has_output = true;
		}
		else
		{
			throw std::runtime_error("unsupported key wrapping option");
		}
	}

	if (!options.has_packet || !options.has_wrapping_key)
	{
		throw std::runtime_error(std::string(unwrap_key_usage()));
	}

	return options;
}

encrypt_options parse_encrypt_options(int argc, arguments argv)
{
	if (argc < 6 || ((argc - 2) % 2) != 0)
	{
		throw std::runtime_error(std::string(packet_command_usage(argv[1])));
	}

	encrypt_options options;
	for (int index = 2; index < argc; index += 2)
	{
		const std::string_view option = argv[index];
		const std::string_view value = argv[index + 1];

		if (option == "--text" || option == "--in")
		{
			if (options.has_plaintext)
			{
				throw std::runtime_error("conflicting input options");
			}
			options.plaintext = option == "--text" ? bytes_from_text(value) : read_file(argv.path(index + 1));
			options.has_plaintext = true;
		}
		else if (option == "--key-hex" || option == "--key-file")
		{
			if (options.has_key)
			{
				throw std::runtime_error("conflicting key options");
			}
			key_from_option(option, argv, index + 1, options.key.bytes());
			options.has_key = true;
		}
		else if (option == "--aad-text" || option == "--aad-hex")
		{
			if (options.has_aad)
			{
				throw std::runtime_error("conflicting AAD options");
			}
			options.aad = aad_from_option(option, value);
			options.has_aad = true;
		}
		else if (option == "--out")
		{
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index + 1);
			options.has_output = true;
		}
		else
		{
			throw std::runtime_error("unsupported packet option");
		}
	}

	if (!options.has_plaintext || !options.has_key)
	{
		throw std::runtime_error(std::string(packet_command_usage(argv[1])));
	}

	return options;
}

decrypt_options parse_decrypt_options(int argc, arguments argv)
{
	if (argc < 6 || ((argc - 2) % 2) != 0)
	{
		throw std::runtime_error(std::string(packet_command_usage(argv[1])));
	}

	decrypt_options options;
	for (int index = 2; index < argc; index += 2)
	{
		const std::string_view option = argv[index];
		const std::string_view value = argv[index + 1];

		if (option == "--packet-hex" || option == "--packet-file")
		{
			if (options.has_packet)
			{
				throw std::runtime_error("conflicting packet options");
			}
			options.packet = option == "--packet-hex" ? anosecurekit::hex_decode(value) : read_file(argv.path(index + 1));
			options.has_packet = true;
		}
		else if (option == "--key-hex" || option == "--key-file")
		{
			if (options.has_key)
			{
				throw std::runtime_error("conflicting key options");
			}
			key_from_option(option, argv, index + 1, options.key.bytes());
			options.has_key = true;
		}
		else if (option == "--aad-text" || option == "--aad-hex")
		{
			if (options.has_aad)
			{
				throw std::runtime_error("conflicting AAD options");
			}
			options.aad = aad_from_option(option, value);
			options.has_aad = true;
		}
		else if (option == "--out")
		{
			reject_duplicate(options.has_output, option);
			options.output = argv.path(index + 1);
			options.has_output = true;
		}
		else
		{
			throw std::runtime_error("unsupported packet option");
		}
	}

	if (!options.has_packet || !options.has_key)
	{
		throw std::runtime_error(std::string(packet_command_usage(argv[1])));
	}

	return options;
}

std::size_t parse_size(std::string_view text)
{
	if (text.empty())
	{
		throw std::runtime_error("byte-size must be a positive decimal integer");
	}

	std::size_t value = 0;
	const char *first = text.data();
	const char *last = text.data() + text.size();
	const auto result = std::from_chars(first, last, value);
	if (result.ec != std::errc{} || result.ptr != last || value == 0)
	{
		throw std::runtime_error("byte-size must be a positive decimal integer");
	}
	return value;
}

} // namespace

namespace anosecurekit::cli
{

int run(int argc, char **text, wchar_t **native)
{
	const arguments argv{text, native};
	// Both exception handlers pass messages to fail() for stderr and exit status 1.
	// Keep diagnostics free of user-supplied secrets even when parsing fails.
	try
	{
		if (argc == 1)
		{
			print_help();
			complete_stdout();
			return 0;
		}

		if (argc == 2 && (std::string_view(argv[1]) == "help" || std::string_view(argv[1]) == "--help"))
		{
			print_help();
			complete_stdout();
			return 0;
		}

		if (argc == 2 && (std::string_view(argv[1]) == "version" || std::string_view(argv[1]) == "--version"))
		{
			print_version();
			complete_stdout();
			return 0;
		}

		// Handle help before dispatch so a usage query never opens a file or reads a key.
		if (argc == 3 && is_arg(argv[1], "help"))
		{
			if (is_arg(argv[2], "file-output"))
			{
				print_file_output_help();
				return 0;
			}
			if (print_command_help(argv[2]))
			{
				complete_stdout();
				return 0;
			}
			return fail("unsupported command");
		}

		if (argc >= 2 && is_arg(argv[1], "version"))
		{
			return fail(version_usage());
		}

		if (argc == 3 && is_arg(argv[1], "token"))
		{
			std::cout << anosecurekit::random_token(parse_size(argv[2])) << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "token"))
		{
			return fail(token_usage());
		}

		if (argc == 4 && is_arg(argv[1], "sha256") && is_arg(argv[2], "--text"))
		{
			std::cout << anosecurekit::hex_encode(anosecurekit::sha256(bytes_from_text(argv[3]))) << '\n';
			complete_stdout();
			return 0;
		}

		if (argc == 4 && is_arg(argv[1], "sha256") && is_arg(argv[2], "--file"))
		{
			std::cout << anosecurekit::hex_encode(anosecurekit::sha256(read_file(argv.path(3)))) << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "sha256"))
		{
			return fail(sha256_usage());
		}

		if (argc == 6 && is_arg(argv[1], "hmac-sha256") && is_arg(argv[2], "--key-hex") &&
		    is_arg(argv[4], "--text"))
		{
			std::cout << anosecurekit::hex_encode(
			                 anosecurekit::hmac_sha256(anosecurekit::hex_decode(argv[3]), bytes_from_text(argv[5])))
			          << '\n';
			complete_stdout();
			return 0;
		}

		if (argc == 6 && is_arg(argv[1], "hmac-sha256") && is_arg(argv[2], "--key-hex") &&
		    is_arg(argv[4], "--file"))
		{
			std::cout
			    << anosecurekit::hex_encode(anosecurekit::hmac_sha256(anosecurekit::hex_decode(argv[3]), read_file(argv.path(5))))
			    << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "hmac-sha256"))
		{
			return fail(hmac_sha256_usage());
		}

		if (argc == 10 && is_arg(argv[1], "hkdf-sha256") && is_arg(argv[2], "--key-hex") &&
		    is_arg(argv[4], "--salt-hex") && is_arg(argv[8], "--out-size") &&
		    (is_arg(argv[6], "--info-hex") || is_arg(argv[6], "--info-text")))
		{
			const anosecurekit::bytes info = is_arg(argv[6], "--info-hex") ? anosecurekit::hex_decode(argv[7])
			                                                               : bytes_from_text(argv[7]);
			std::cout << anosecurekit::hex_encode(anosecurekit::hkdf_sha256(
			                 anosecurekit::hex_decode(argv[3]), anosecurekit::hex_decode(argv[5]), info, parse_size(argv[9])))
			          << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "hkdf-sha256"))
		{
			return fail(hkdf_sha256_usage());
		}

		if (argc == 4 && is_arg(argv[1], "hex-encode") && is_arg(argv[2], "--text"))
		{
			std::cout << anosecurekit::hex_encode(bytes_from_text(argv[3])) << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "hex-encode"))
		{
			return fail(hex_encode_usage());
		}

		if (argc == 4 && is_arg(argv[1], "hex-decode") && is_arg(argv[2], "--text"))
		{
			write_bytes(anosecurekit::hex_decode(argv[3]));
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "hex-decode"))
		{
			return fail(hex_decode_usage());
		}

		if (argc == 4 && is_arg(argv[1], "base64url-encode") && is_arg(argv[2], "--text"))
		{
			std::cout << anosecurekit::base64url_encode(bytes_from_text(argv[3])) << '\n';
			complete_stdout();
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "base64url-encode"))
		{
			return fail(base64url_encode_usage());
		}

		if (argc == 4 && is_arg(argv[1], "base64url-decode") && is_arg(argv[2], "--text"))
		{
			write_bytes(anosecurekit::base64url_decode(argv[3]));
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "base64url-decode"))
		{
			return fail(base64url_decode_usage());
		}

		if (argc == 4 && is_arg(argv[1], "keygen") && is_arg(argv[2], "--out"))
		{
			write_generated_key(argv.path(3));
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "keygen"))
		{
			return fail(keygen_usage());
		}

		if (argc >= 2 && is_arg(argv[1], "wrap-key"))
		{
			const wrap_key_options options = parse_wrap_key_options(argc, argv);
			const anosecurekit::bytes packet = anosecurekit::wrap_key(options.key.bytes(), options.wrapping_key.bytes());
			if (options.has_output)
			{
				write_binary_file(options.output, packet);
			}
			else
			{
				std::cout << anosecurekit::hex_encode(packet) << '\n';
				complete_stdout();
			}
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "unwrap-key"))
		{
			const unwrap_key_options options = parse_unwrap_key_options(argc, argv);
			const anosecurekit::key256 key = anosecurekit::unwrap_key(options.packet, options.wrapping_key.bytes());
			if (options.has_output)
			{
				write_key_file(options.output, key);
			}
			else
			{
				std::cout << anosecurekit::hex_encode(key) << '\n';
				complete_stdout();
			}
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "encrypt"))
		{
			const encrypt_options options = parse_encrypt_options(argc, argv);
			const anosecurekit::bytes packet = anosecurekit::encrypt(options.plaintext, options.key.bytes(), options.aad);
			if (options.has_output)
			{
				write_binary_file(options.output, packet);
			}
			else
			{
				std::cout << anosecurekit::hex_encode(packet) << '\n';
				complete_stdout();
			}
			return 0;
		}

		if (argc >= 2 && is_arg(argv[1], "decrypt"))
		{
			const decrypt_options options = parse_decrypt_options(argc, argv);
			const anosecurekit::bytes plaintext = anosecurekit::decrypt(options.packet, options.key.bytes(), options.aad);
			if (options.has_output)
			{
				write_binary_file(options.output, plaintext);
			}
			else
			{
				write_bytes(plaintext);
			}
			return 0;
		}

		// Use the path API when both endpoints are files. On open, it publishes
		// the destination only after the entire input authenticates. Ordinary
		// stdout can receive earlier chunks. Verification discards plaintext.
		if (argc >= 2 && (is_arg(argv[1], "seal-file") || is_arg(argv[1], "open-file") || is_arg(argv[1], "verify-file")))
		{
			const file_command_options options = parse_file_command_options(argc, argv);
			const bool uses_standard_stream = options.input_is_stdin || options.output_is_stdout;

			if (is_arg(argv[1], "seal-file"))
			{
				if (uses_standard_stream)
				{
					run_streaming_file_command(options, [&](std::istream &input, std::ostream &output) {
						anosecurekit::seal_file(input, output, options.key.bytes(), options.aad);
					});
				}
				else
				{
					anosecurekit::seal_file(options.input, options.output, options.key.bytes(), options.aad);
				}
			}
			else if (is_arg(argv[1], "open-file"))
			{
				if (uses_standard_stream)
				{
					run_streaming_file_command(options, [&](std::istream &input, std::ostream &output) {
						anosecurekit::open_file(input, output, options.key.bytes(), options.aad);
					});
				}
				else
				{
					anosecurekit::open_file(options.input, options.output, options.key.bytes(), options.aad);
				}
			}
			else
			{
				run_verify_file_command(options, [&](std::istream &input) {
					anosecurekit::verify_file(input, options.key.bytes(), options.aad);
				});
			}
			return 0;
		}

		// Password commands follow the same output rules, but require exactly one
		// password source and derive the file key from the SKP1 header and password.
		if (argc >= 2 && (is_arg(argv[1], "seal-file-password") || is_arg(argv[1], "open-file-password") ||
		                     is_arg(argv[1], "verify-file-password")))
		{
			const password_file_command_options options = parse_password_file_command_options(argc, argv);
			const bool uses_standard_stream = options.input_is_stdin || options.output_is_stdout;

			if (is_arg(argv[1], "seal-file-password"))
			{
				if (uses_standard_stream)
				{
					run_streaming_file_command(options, [&](std::istream &input, std::ostream &output) {
						anosecurekit::seal_file_with_password(input, output, options.password.bytes(), options.aad);
					});
				}
				else
				{
					anosecurekit::seal_file_with_password(options.input, options.output, options.password.bytes(), options.aad);
				}
			}
			else if (is_arg(argv[1], "open-file-password"))
			{
				if (uses_standard_stream)
				{
					run_streaming_file_command(options, [&](std::istream &input, std::ostream &output) {
						anosecurekit::open_file_with_password(input, output, options.password.bytes(), options.aad);
					});
				}
				else
				{
					anosecurekit::open_file_with_password(options.input, options.output, options.password.bytes(), options.aad);
				}
			}
			else
			{
				run_verify_file_command(options, [&](std::istream &input) {
					anosecurekit::verify_file_with_password(input, options.password.bytes(), options.aad);
				});
			}
			return 0;
		}

		return fail("unsupported command");
	}
	catch (const anosecurekit::error &e)
	{
		return fail(e.what());
	}
	catch (const std::exception &e)
	{
		return fail(e.what());
	}
}

} // namespace anosecurekit::cli
