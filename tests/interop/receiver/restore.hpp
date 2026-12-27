// SPDX-License-Identifier: MPL-2.0
// Linux reference receiver. Directory descriptor must be private and trusted.
#pragma once
#include <anosecurekit/file.hpp>
#include <atomic>
#include <cerrno>
#include <fcntl.h>
#include <functional>
#include <mutex>
#include <ostream>
#include <streambuf>
#include <string>
#include <unistd.h>
#include <utility>

namespace receiver
{
enum class result
{
	published,
	cancelled,
	rejected,
	write_error,
	conflict,
	publish_error,
	already_started
};
class operation
{
	std::function<void(size_t)> progress;
	std::mutex gate;
	bool cancelled = false, done = false, started = false;
	std::atomic<size_t> staged{0};
	struct sink final : std::streambuf
	{
		int fd;
		operation &op;
		bool failed = false;
		sink(int fd, operation &op) : fd(fd), op(op)
		{
		}
		~sink() override
		{
			::close(fd);
		}
		std::streamsize xsputn(const char *data, std::streamsize len) override
		{
			std::streamsize off = 0;
			while (off < len)
			{
				if (op.stopping())
					break;
				auto n = ::write(fd, data + off, len - off);
				if (n < 0 && errno == EINTR)
					continue;
				if (n <= 0)
				{
					failed = true;
					break;
				}
				off += n;
				auto count = op.staged.fetch_add(n) + n;
				if (op.progress)
					op.progress(count);
			}
			return off;
		}
		int_type overflow(int_type ch) override
		{
			if (traits_type::eq_int_type(ch, traits_type::eof()))
				return traits_type::not_eof(ch);
			char byte = traits_type::to_char_type(ch);
			return xsputn(&byte, 1) == 1 ? ch : traits_type::eof();
		}
	};
	bool stopping()
	{
		std::lock_guard lock(gate);
		return cancelled;
	}
	result finish(result state)
	{
		std::lock_guard lock(gate);
		done = true;
		return cancelled ? result::cancelled : state;
	}

public:
	explicit operation(std::function<void(size_t)> on_progress = {}) : progress(std::move(on_progress))
	{
	}
	size_t bytes_staged() const
	{
		return staged.load();
	}
	bool cancel()
	{
		std::lock_guard lock(gate);
		if (done)
			return false;
		cancelled = true;
		return true;
	}
	// The trusted producer must return only after authentication and consumer success.
	template <class Producer>
	result run(int dir, const std::string &name, Producer produce)
	{
		{
			std::lock_guard lock(gate);
			if (started)
				return result::already_started;
			started = true;
			if (cancelled)
			{
				done = true;
				return result::cancelled;
			}
		}
		if (name.empty() || name == "." || name == ".." || name.find('/') != std::string::npos ||
		    name.find('\0') != std::string::npos)
			return finish(result::rejected);
		int fd = ::openat(dir, ".", O_TMPFILE | O_RDWR | O_CLOEXEC, 0600);
		if (fd < 0)
			return finish(result::write_error);
		sink target(fd, *this);
		std::ostream out(&target);
		try
		{
			produce(out);
			out.flush();
		}
		catch (...)
		{
			return finish(target.failed ? result::write_error : result::rejected);
		}
		if (!out || target.failed || ::fsync(fd) != 0)
			return finish(result::write_error);
		std::lock_guard lock(gate);
		done = true;
		if (cancelled)
			return result::cancelled;
		if (::linkat(fd, "", dir, name.c_str(), AT_EMPTY_PATH) == 0)
			return result::published;
		return errno == EEXIST ? result::conflict : result::publish_error;
	}
};
} // namespace receiver
