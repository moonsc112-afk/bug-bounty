// Manual StatefulWriter/StatefulReader pair, no discovery.
// Proves writer/reader transport and lets a listener invoke the real
// generated deserializer without relying on discovery or a built-in writer.
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#define private public
#define protected public
#include <fastdds/rtps/RTPSDomain.hpp>
#include <fastdds/rtps/participant/RTPSParticipant.hpp>
#include <fastdds/rtps/attributes/RTPSParticipantAttributes.hpp>
#include <fastdds/rtps/attributes/WriterAttributes.hpp>
#include <fastdds/rtps/attributes/ReaderAttributes.hpp>
#include <fastdds/rtps/attributes/HistoryAttributes.hpp>
#include <fastdds/rtps/history/WriterHistory.hpp>
#include <fastdds/rtps/history/ReaderHistory.hpp>
#include <fastdds/rtps/reader/ReaderListener.hpp>
#include <fastdds/rtps/common/Locator.hpp>
#include <fastdds/rtps/common/RemoteLocators.hpp>
#include <fastdds/utils/IPLocator.hpp>
#include "rtps/participant/RTPSParticipantImpl.hpp"
#include "rtps/writer/StatefulWriter.hpp"
#include "rtps/reader/StatefulReader.hpp"
#include "rtps/builtin/data/ReaderProxyData.hpp"
#include "rtps/builtin/data/WriterProxyData.hpp"
#undef protected
#undef private

using namespace eprosima::fastdds;
using namespace eprosima::fastdds::rtps;
using namespace eprosima::fastdds::dds;

namespace
{

class CountingListener : public ReaderListener
{
public:
  std::atomic<int> count{0};

  void on_new_cache_change_added(
    RTPSReader*,
    const CacheChange_t* const) override
  {
    ++count;
    // Call the target's real deserializer here, for example:
    // TypeLookup_Reply reply;
    // TypeLookup_ReplyPubSubType type;
    // type.deserialize(payload, &reply);
  }
};

}  // namespace

int main()
{
  RTPSParticipantAttributes pattr;
  pattr.name = "manual-writer-reader";
  pattr.builtin.discovery_config.discoveryProtocol = DiscoveryProtocol::NONE;

  Locator_t locator;
  locator.kind = LOCATOR_KIND_UDPv4;
  locator.port = 54000;
  IPLocator::setIPv4(locator, "127.0.0.1");
  pattr.defaultUnicastLocatorList.push_back(locator);

  auto* participant = RTPSDomain::createParticipant(0, true, pattr);
  if (!participant)
  {
    std::puts("createParticipant failed");
    return 1;
  }

  auto* rimpl = participant->mp_impl;
  if (!rimpl)
  {
    std::puts("no impl");
    return 2;
  }

  HistoryAttributes hatt;
  hatt.payloadMaxSize = 4096;
  hatt.initialReservedCaches = 10;
  hatt.maximumReservedCaches = 100;

  WriterAttributes watt;
  watt.endpoint.topicKind = NO_KEY;
  watt.endpoint.reliabilityKind = RELIABLE;
  watt.endpoint.durabilityKind = VOLATILE;
  watt.mode = SYNCHRONOUS_WRITER;

  ReaderAttributes ratt;
  ratt.endpoint.topicKind = NO_KEY;
  ratt.endpoint.reliabilityKind = RELIABLE;
  ratt.endpoint.durabilityKind = VOLATILE;
  ratt.expects_inline_qos = false;

  WriterHistory* wh = new WriterHistory(hatt);
  ReaderHistory* rh = new ReaderHistory(hatt);
  CountingListener listener;

  RTPSWriter* writer = nullptr;
  RTPSReader* reader = nullptr;
  if (!rimpl->createWriter(&writer, watt, wh, nullptr))
  {
    std::puts("createWriter failed");
    return 3;
  }
  if (!rimpl->createReader(&reader, ratt, rh, &listener))
  {
    std::puts("createReader failed");
    return 4;
  }

  NetworkFactory& network = rimpl->network_factory();
  RemoteLocatorList locators(1, 0);
  locators.add_unicast_locator(locator);

  ReaderProxyData rpd(1, 0);
  rpd.guid = reader->getGuid();
  rpd.topic_kind = NO_KEY;
  rpd.reliability.kind = RELIABLE_RELIABILITY_QOS;
  rpd.durability.kind = VOLATILE_DURABILITY_QOS;
  rpd.set_remote_locators(locators, network, true, true);

  WriterProxyData wpd(1, 0);
  wpd.guid = writer->getGuid();
  wpd.topic_kind = NO_KEY;
  wpd.reliability.kind = RELIABLE_RELIABILITY_QOS;
  wpd.durability.kind = VOLATILE_DURABILITY_QOS;
  wpd.set_remote_locators(locators, network, true, true);

  auto* sw = dynamic_cast<StatefulWriter*>(writer);
  auto* sr = dynamic_cast<StatefulReader*>(reader);
  if (!sw || !sr)
  {
    std::puts("dynamic_cast failed");
    return 5;
  }

  const bool writer_match = sw->matched_reader_add_edp(rpd);
  const bool reader_match = sr->matched_writer_add_edp(wpd);
  std::printf("match writer=%d reader=%d\n", writer_match ? 1 : 0, reader_match ? 1 : 0);

  const std::vector<uint8_t> payload = {0x00, 0x00, 0x00, 0x00};

  auto* change = wh->create_change(static_cast<uint32_t>(payload.size()), ALIVE);
  if (!change)
  {
    std::puts("create_change failed");
    return 6;
  }
  std::memcpy(change->serializedPayload.data, payload.data(), payload.size());
  change->serializedPayload.length = static_cast<uint32_t>(payload.size());
  const bool added = wh->add_change(change);
  std::printf("add_change=%d\n", added ? 1 : 0);

  std::this_thread::sleep_for(std::chrono::seconds(3));
  std::printf("listener=%d reader_history=%zu writer_history=%zu\n",
              listener.count.load(), rh->getHistorySize(), wh->getHistorySize());

  RTPSDomain::removeRTPSParticipant(participant);
  return listener.count.load() > 0 ? 0 : 7;
}
