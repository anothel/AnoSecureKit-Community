// SPDX-License-Identifier: MPL-2.0
#include "../../src/cli/secret_storage.hpp"

#include <new>
#include <type_traits>

#include <gtest/gtest.h>

namespace
{

using anosecurekit::cli::detail::byte_array_storage;
using anosecurekit::cli::detail::secret_array;
using anosecurekit::cli::detail::secret_buffer;

constexpr std::byte marker{0x42};

struct checked_storage
{
	static inline int releases = 0;
	static inline bool fail_next_allocation = false;

	static std::byte *allocate(std::size_t size)
	{
		if (std::exchange(fail_next_allocation, false))
			throw std::bad_alloc();
		return byte_array_storage::allocate(size);
	}

	static void release(std::span<std::byte> bytes) noexcept
	{
		++releases;
		EXPECT_TRUE(std::all_of(bytes.begin(), bytes.end(), [](std::byte byte) { return byte == std::byte{}; }));
		byte_array_storage::release(bytes);
	}
};

using buffer = secret_buffer<checked_storage>;
static_assert(!std::is_copy_constructible_v<buffer>);
static_assert(!std::is_copy_constructible_v<secret_array<32>>);

TEST(CliSecretStorage, BackspaceOverwritesLiveSlot)
{
	buffer secret;
	secret.pop_back();
	secret.push_back(marker);
	secret.push_back(marker);
	const auto live_bytes = secret.bytes();

	secret.pop_back();

	EXPECT_EQ(secret.size(), 1u);
	EXPECT_EQ(live_bytes[0], marker);
	EXPECT_EQ(live_bytes[1], std::byte{});
}

TEST(CliSecretStorage, GrowthAndDestructionWipeBeforeRelease)
{
	const int before = checked_storage::releases;
	{
		buffer secret;
		secret.reserve(2);
		const std::array initial{marker, std::byte{}};
		secret.append(initial);
		secret.push_back(marker);
		EXPECT_EQ(checked_storage::releases, before + 1);
		ASSERT_EQ(secret.size(), 3u);
		EXPECT_EQ(secret.bytes()[0], marker);
		EXPECT_EQ(secret.bytes()[1], std::byte{});
		EXPECT_EQ(secret.bytes()[2], marker);
	}
	EXPECT_EQ(checked_storage::releases, before + 2);
}

TEST(CliSecretStorage, MoveTransfersBufferAndWipesReplacedAllocation)
{
	const int before = checked_storage::releases;
	{
		buffer source;
		source.push_back(marker);
		const auto *original = source.bytes().data();
		buffer moved(std::move(source));
		EXPECT_TRUE(source.empty());
		EXPECT_EQ(moved.bytes().data(), original);

		buffer destination;
		destination.push_back(std::byte{0x12});
		destination = std::move(moved);
		EXPECT_EQ(checked_storage::releases, before + 1);
		EXPECT_TRUE(moved.empty());
		ASSERT_EQ(destination.bytes().data(), original);
		EXPECT_EQ(destination.bytes().front(), marker);
	}
	EXPECT_EQ(checked_storage::releases, before + 2);
}

TEST(CliSecretStorage, AllocationFailurePreservesOwnerAndUnwindsSafely)
{
	const int before = checked_storage::releases;
	{
		buffer secret;
		secret.reserve(1);
		secret.push_back(marker);
		checked_storage::fail_next_allocation = true;
		EXPECT_THROW(secret.push_back(marker), std::bad_alloc);
		EXPECT_EQ(checked_storage::releases, before);
		ASSERT_EQ(secret.size(), 1u);
		EXPECT_EQ(secret.bytes().front(), marker);
	}
	EXPECT_EQ(checked_storage::releases, before + 1);

	EXPECT_THROW(
	    [] {
		    buffer secret;
		    secret.reserve(1);
		    secret.push_back(marker);
		    checked_storage::fail_next_allocation = true;
		    secret.push_back(marker);
	    }(),
	    std::bad_alloc);
	EXPECT_EQ(checked_storage::releases, before + 2);
}

TEST(CliSecretStorage, FixedOwnerMovesWipeSourceWhileLive)
{
	secret_array<32> source;
	source.bytes().fill(marker);
	secret_array<32> moved(std::move(source));
	EXPECT_EQ(source.bytes(), (std::array<std::byte, 32>{}));
	EXPECT_EQ(moved.bytes().back(), marker);

	moved.bytes().front() = std::byte{};
	source = std::move(moved);
	EXPECT_EQ(moved.bytes(), (std::array<std::byte, 32>{}));
	EXPECT_EQ(source.bytes().front(), std::byte{});
	EXPECT_EQ(source.bytes().back(), marker);
}

} // namespace
