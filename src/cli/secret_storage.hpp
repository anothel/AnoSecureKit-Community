// SPDX-License-Identifier: MPL-2.0
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <limits>
#include <new>
#include <span>
#include <utility>

namespace anosecurekit::cli::detail
{

// Kept in the CLI so shared builds do not depend on a hidden library symbol.
inline void wipe_secret(std::span<std::byte> bytes) noexcept
{
	for (volatile std::byte &byte : bytes)
	{
		byte = std::byte{};
	}
}

template <std::size_t Size>
class secret_array
{
public:
	secret_array() = default;
	secret_array(const secret_array &) = delete;
	secret_array &operator=(const secret_array &) = delete;

	secret_array(secret_array &&other) noexcept
	    : bytes_(other.bytes_)
	{
		wipe_secret(other.bytes_);
	}

	secret_array &operator=(secret_array &&other) noexcept
	{
		if (this != &other)
		{
			bytes_ = other.bytes_;
			wipe_secret(other.bytes_);
		}
		return *this;
	}

	~secret_array()
	{
		wipe_secret(bytes_);
	}

	std::array<std::byte, Size> &bytes() noexcept
	{
		return bytes_;
	}
	const std::array<std::byte, Size> &bytes() const noexcept
	{
		return bytes_;
	}

private:
	std::array<std::byte, Size> bytes_{};
};

struct byte_array_storage
{
	static std::byte *allocate(std::size_t size)
	{
		return new std::byte[size]{};
	}

	static void release(std::span<std::byte> bytes) noexcept
	{
		delete[] bytes.data();
	}
};

// Storage supplies a live byte array until release. The CLI uses ordinary
// array allocation, and the private unit test exercises this same contract.
template <typename Storage = byte_array_storage>
class secret_buffer
{
public:
	secret_buffer() = default;
	secret_buffer(const secret_buffer &) = delete;
	secret_buffer &operator=(const secret_buffer &) = delete;

	secret_buffer(secret_buffer &&other) noexcept
	{
		swap(other);
	}

	secret_buffer &operator=(secret_buffer &&other) noexcept
	{
		if (this != &other)
		{
			secret_buffer incoming(std::move(other));
			swap(incoming);
		}
		return *this;
	}

	~secret_buffer()
	{
		release();
	}

	std::span<const std::byte> bytes() const noexcept
	{
		return {data_, size_};
	}
	std::size_t size() const noexcept
	{
		return size_;
	}
	bool empty() const noexcept
	{
		return size_ == 0;
	}

	void reserve(std::size_t capacity)
	{
		if (capacity <= capacity_)
			return;

		auto *replacement = Storage::allocate(capacity);
		if (size_ != 0)
			std::copy_n(data_, size_, replacement);
		release();
		data_ = replacement;
		capacity_ = capacity;
	}

	void push_back(std::byte byte)
	{
		grow_for(1);
		data_[size_++] = byte;
	}

	// The caller supplies bytes from a separate buffer.
	void append(std::span<const std::byte> bytes)
	{
		if (bytes.empty())
			return;

		grow_for(bytes.size());
		std::copy(bytes.begin(), bytes.end(), data_ + size_);
		size_ += bytes.size();
	}

	void pop_back() noexcept
	{
		if (!empty())
			wipe_secret({data_ + --size_, 1});
	}

private:
	void grow_for(std::size_t count)
	{
		constexpr auto max = std::numeric_limits<std::size_t>::max();
		if (count > max - size_)
			throw std::bad_array_new_length();

		const auto required = size_ + count;
		if (required > capacity_)
		{
			const auto grown = capacity_ <= max / 2 ? capacity_ * 2 : max;
			reserve(std::max({std::size_t{64}, required, grown}));
		}
	}

	void release() noexcept
	{
		if (data_ != nullptr)
		{
			std::span<std::byte> allocation{data_, capacity_};
			wipe_secret(allocation);
			Storage::release(allocation);
		}
	}

	void swap(secret_buffer &other) noexcept
	{
		std::swap(data_, other.data_);
		std::swap(size_, other.size_);
		std::swap(capacity_, other.capacity_);
	}

	std::byte *data_ = nullptr;
	std::size_t size_ = 0;
	std::size_t capacity_ = 0;
};

} // namespace anosecurekit::cli::detail
