# MCAP and rosbag2 parser fuzzing

Use this for `rosbag2_storage_mcap` and the C++ MCAP reader. MCAP is a local bag
file parser, not a network path. Treat a clean campaign as parser hardening, not
as a remote finding or a payout path.

## Build

MCAP C++ is header-only. Clone the upstream repository and include its `cpp/mcap/include`
directory. Link `zstd` and `lz4` unless the harness defines
`MCAP_COMPRESSION_NO_ZSTD` and `MCAP_COMPRESSION_NO_LZ4`.

```bash
clang++ -std=c++17 -O1 -g -fno-omit-frame-pointer \
  -fsanitize=fuzzer,address \
  -I/path/to/mcap/cpp/mcap/include fuzz_mcap.cpp -o fuzz_mcap -lzstd -llz4
```

Define `MCAP_IMPLEMENTATION` in exactly one translation unit before including
`mcap/reader.hpp` or `mcap/writer.hpp`.

## In-memory harness

Implement `mcap::IReadable` over the fuzzer bytes. `read()` points the output at
the input slice and returns the clamped count; it does not allocate or copy.

```cpp
class MemoryReader : public mcap::IReadable
{
public:
    MemoryReader(const uint8_t * data, size_t size) : data_(data), size_(size) {}
    uint64_t size() const override { return size_; }
    uint64_t read(std::byte ** output, uint64_t offset, uint64_t requested) override
    {
        if (offset >= size_) return 0;
        const uint64_t count = std::min(requested, size_ - offset);
        *output = reinterpret_cast<std::byte *>(const_cast<uint8_t *>(data_ + offset));
        return count;
    }
private:
    const uint8_t * data_;
    size_t size_;
};
```

Then open, parse the summary, and iterate messages. Catch every exception,
because malformed MCAP records can return error statuses or throw.

```cpp
mcap::McapReader reader;
if (!reader.open(source).ok()) return 0;
reader.readSummary(mcap::ReadSummaryMethod::AllowFallbackScan,
        [](const mcap::Status &) {});
auto view = reader.readMessages([](const mcap::Status &) {});
for (auto it = view.begin(); it != view.end(); ++it) { (void)*it; }
reader.close();
```

## Valid seed

A random seed is rejected before the parser reaches records. Generate a valid
MCAP with `mcap::McapWriter`, a schema, a channel, and one message, then copy it
into the corpus. A 659-byte one-message file is enough to start.

## Baseline and limits

A smoke run on the one-message seed reaches millions of executions with no
crash. That is only a baseline, not a robustness claim. Keep MCAP off the
remote/ZDI route: the input is a local file. If a campaign stays clean, stop
rather than calling the parser robust.
