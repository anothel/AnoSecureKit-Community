// SPDX-License-Identifier: MPL-2.0
#include "restore.hpp"
#include <csignal>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <future>
#include <iostream>
#include <iterator>
#include <sstream>
#include <stdexcept>
#include <sys/resource.h>
#include <sys/stat.h>
namespace fs = std::filesystem;
namespace ask = anosecurekit;
using namespace receiver;
// Always evaluate checks, including side effects in Release builds.
// A failure inside the producer must not be mistaken for an expected exception.
void check(bool ok)
{
	if (!ok)
	{
		std::cerr << "receiver invariant failed\n";
		std::exit(EXIT_FAILURE);
	}
}
int main()
{
	auto pattern = (fs::temp_directory_path() / "ask-receiver-XXXXXX").string();
	check(::mkdtemp(pattern.data()) != nullptr);
	const fs::path root(pattern);
	const auto output = root / "output";
	auto previous = std::signal(SIGXFSZ, SIG_IGN);
	check(previous != SIG_ERR);
	int dir = open(root.c_str(), O_DIRECTORY | O_CLOEXEC | O_RDONLY);
	check(dir >= 0);
	ask::key256 fixture{};
	std::string payload(1048579, 'x');
	payload[37] = 0;
	for (bool pw : {false, true})
	{
		std::istringstream raw(payload);
		std::ostringstream packet;
		if (pw)
			ask::seal_file_with_password(raw, packet, fixture);
		else
			ask::seal_file(raw, packet, fixture);
		for (std::string test : {"ok", "before", "writing", "precommit", "after", "auth", "receiver", "collision", "invalid", "emptyname", "badbit", "limit"})
		{
			std::cout << (pw ? "SKP1 " : "SKF1 ") << test << " " << std::flush;
			size_t seen = 0;
			operation op([&](size_t n) {
				check(n > seen);
				if (!seen && test == "writing")
				{
					check(n < payload.size() && !fs::exists(output));
					check(std::async(std::launch::async, [&] { return op.cancel(); }).get());
				}
				seen = n;
			});
			bool called = false;
			rlimit prior{};
			check(!getrlimit(RLIMIT_FSIZE, &prior));
			if (test == "limit")
			{
				auto low = prior;
				low.rlim_cur = 4096;
				check(!setrlimit(RLIMIT_FSIZE, &low));
			}
			std::string data = packet.str();
			if (test == "auth")
				data.back() ^= 1;
			std::istringstream in(data);
			if (test == "before")
				check(op.cancel());
			if (test == "collision")
				std::ofstream(output) << "keep";
			auto produce = [&](std::ostream &out) {
				called = true;
				if (pw)
					ask::open_file_with_password(in, out, fixture);
				else
					ask::open_file(in, out, fixture);
				if (test != "collision")
					check(!fs::exists(output));
				if (test == "receiver")
					throw std::runtime_error("receiver");
				if (test == "badbit")
					out.setstate(std::ios::badbit);
				if (test == "precommit")
					check(std::async(std::launch::async, [&] { return op.cancel(); }).get());
			};
			auto state = op.run(dir, test == "invalid" ? "../bad" : test == "emptyname" ? ""
			                                                                            : "output",
			    produce);
			if (test == "limit")
			{
				check(!setrlimit(RLIMIT_FSIZE, &prior));
				check(seen == 4096);
			}
			if (test == "writing")
				check(seen > 0 && seen < payload.size());
			if (test == "after")
				check(!std::async(std::launch::async, [&] { return op.cancel(); }).get());
			check(!op.cancel());
			check(op.run(dir, "again", produce) == result::already_started);
			check(called == (test != "before" && test != "invalid" && test != "emptyname"));
			if (test == "ok" || test == "after")
				check(state == result::published);
			else if (test == "collision")
				check(state == result::conflict);
			else if (test == "before" || test == "writing" || test == "precommit")
				check(state == result::cancelled);
			else if (test == "badbit" || test == "limit")
				check(state == result::write_error);
			else
				check(state == result::rejected);
			if (state == result::published || state == result::conflict)
			{
				std::ifstream f(output);
				std::string actual((std::istreambuf_iterator<char>(f)), {});
				check(actual == (state == result::published ? payload : "keep"));
				if (state == result::published)
				{
					struct stat st{};
					check(stat(output.c_str(), &st) == 0 && (st.st_mode & 0777) == 0600);
					check(op.bytes_staged() == payload.size());
				}
				check(fs::remove(output));
			}
			check(fs::is_empty(root));
			std::cout << "PASS" << std::endl;
		}
	}
	check(close(dir) == 0);
	check(fs::remove(root));
	check(std::signal(SIGXFSZ, previous) != SIG_ERR);
}
