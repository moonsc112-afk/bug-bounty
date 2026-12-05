#!/usr/bin/env python3
"""Send one Unitree DDS API request and print the matching response.

Run on the robot's PC2 when possible; otherwise use a host with cyclonedds and
a copy of the target module's ``unitree_api`` package. Set the DDS config the
services use, commonly::

    export CYCLONEDDS_URI=/unitree/etc/cyclonedds.xml

Safe examples::

    python unitree_dds_request.py \
      --topic rt/api/bashrunner/request --api-id 1001 \
      --parameter '{"script": "get_ip_address.sh"}' \
      --module-dir /unitree/module/bashrunner

    python unitree_dds_request.py \
      --topic rt/api/gpt/request --api-id 1006 \
      --parameter '[{"uid": "probe", "content": "hello"}]' \
      --module-dir /unitree/module/chat_go

Do not send calibration or motor scripts to a live robot.
"""

import argparse
import json
import sys
import time


def build_request(identity_id, api_id, parameter):
    return {
        "identity_id": identity_id,
        "api_id": api_id,
        "parameter": parameter,
    }


def dry_run(req, topic, response_topic):
    print("topic:", topic)
    print("response_topic:", response_topic)
    print(json.dumps(req, indent=2, ensure_ascii=False))


def run(req, topic, response_topic, module_dir, timeout):
    if module_dir:
        sys.path.insert(0, module_dir)

    from cyclonedds.core import Policy, Qos
    from cyclonedds.domain import DomainParticipant
    from cyclonedds.pub import DataWriter
    from cyclonedds.sub import DataReader
    from cyclonedds.topic import Topic
    from cyclonedds.util import duration
    from unitree_api.msg.dds_ import (
        Request_,
        RequestHeader_,
        RequestIdentity_,
        RequestLease_,
        RequestPolicy_,
        Response_,
    )

    qos = Qos(
        Policy.Reliability.Reliable(duration(seconds=10)),
        Policy.History.KeepLast(10),
    )

    participant = DomainParticipant(0)
    writer = DataWriter(participant, Topic(participant, topic, Request_, qos=qos))
    reader = DataReader(participant, Topic(participant, response_topic, Response_))

    identity = RequestIdentity_(req["identity_id"], req["api_id"])
    header = RequestHeader_(
        identity=identity,
        lease=RequestLease_(0),
        policy=RequestPolicy_(1, True),
    )
    message = Request_(header=header, parameter=req["parameter"], binary=[0])
    writer.write(message)

    deadline = time.time() + timeout
    while time.time() < deadline:
        samples = reader.take()
        if samples:
            for sample in samples:
                print("api_id=%s code=%s" % (
                    sample.header.identity.api_id,
                    sample.header.status.code,
                ))
                print("data=", sample.data)
            return 0
        time.sleep(0.1)

    print("no response within %.1fs" % timeout)
    return 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--response-topic", default=None)
    parser.add_argument("--api-id", type=int, required=True)
    parser.add_argument("--identity-id", type=int, default=0)
    parser.add_argument("--parameter", default="")
    parser.add_argument("--module-dir", default="")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    response_topic = args.response_topic
    if not response_topic:
        response_topic = args.topic.replace("/request", "/response")

    req = build_request(args.identity_id, args.api_id, args.parameter)
    if args.dry_run:
        dry_run(req, args.topic, response_topic)
        return 0

    try:
        return run(req, args.topic, response_topic, args.module_dir, args.timeout)
    except Exception as exc:
        print("failed:", type(exc).__name__, exc)
        print("Check cyclonedds, --module-dir, and CYCLONEDDS_URI.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
