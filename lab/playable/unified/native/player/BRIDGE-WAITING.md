# #546 — authenticated effective-secure WAITING, additive bridge candidate

**Source-only; no runtime, network or host change.** Existing player-host
source and all raw/effective secure-profile checks remain unchanged. The
previous network-none proposal remains useful as a refusal diagnosis, not
as a genuine WAITING test. This module has no executable entrypoint;
`BRIDGE_ARMED=False` and `APPROVED_EGRESS_SCOPE=None`, in addition to the
existing smoke helper's independent source lock, seed receipt and image
pins. Never arm from environment variables alone.

## Why ordinary NAT is needed and what is not proven

Bytecode of exact Minecraft 1.21.1 SRG SHA256
`26ca9c40d7e1681190b428583c38816852218e78df3f8bdb60a59a78503aec71`
shows that `DedicatedServer.enforceSecureProfile()` requires raw
online-mode/enforce-secure-profile and a nonempty PROFILE_KEY service
collection. Exact Authlib 6.0.54 SHA256
`319ea7b53b5e52f62ad3e2b81e9db7f0751240edac548bd74f5f19e35dc21a3b`
shows the production services host constant
`https://api.minecraftservices.com`, the concatenation suffix
`/publickeys`, and the ordinary unauthenticated MinecraftClient service
request. The key set is EMPTY when this request does not obtain a result.
No account token or player's credential is needed for this public service
GET, and no username resolution/login is attempted in this smoke.

Expected legitimate outbound protocol: DNS resolution and HTTPS/TLS TCP
443 to the official production public-key service. No custom auth URL,
proxy, key injection, TLS bypass, fabricated credential or session. These
are observed source requirements, **not an execution trace**.

Standard Docker IPv4 bridge NAT allows outbound traffic and is **not** a
destination/port-restricted egress policy. It may permit other public and
private destinations reachable by the disposable host. Neither disabled
ICC nor an unpublished port filters egress. This candidate deliberately
does not claim that traffic is limited to Mojang, or that inspect output
can attest host firewall rules, daemon configuration or arbitrary other
proxies. Destination restriction requires separately reviewed egress
firewall/proxy/network infrastructure; do not install it or change daemon
rules implicitly. Keep this candidate inert unless the exact owned one-shot
review explicitly accepts ordinary NAT in the disposable GitHub-hosted
runner (`APPROVED_EGRESS_SCOPE = EGRESS_SCOPE`) or independently qualifies
a more restrictive topology. Never use a personal/user-home daemon for
this smoke. If topology differs, fail; no fallback to host network, public
port, fake keys or raw-insecure mode.

## Exact owned bridge contract

The reviewed one-shot first creates a dedicated bridge in its disposable
local Linux Docker Engine >=28.0.0 (default Unix socket, non-Swarm),
with exact random 32-hex session label and unique name. No shared or
pre-existing network, no other peer. The caller chooses and verifies a
nonoverlapping RFC1918 IPv4 subnet/gateway; the pure
`network_create_args(session, subnet, gateway)` helper describes the
reviewed arguments but never executes them. Required bridge options
match the transport agent's exact contract:

- IPv4 enabled, IPv6 disabled; non-internal (genuine auth egress).
- ICC disabled, standard NAT gateway, masquerade true,
  host-binding IPv4 127.0.0.1. No trusted interfaces or direct routing
  option. No published ports at all; this is **not** the player relay.
- Caller captures the actual successful Docker network ID; passes
  `network_receipt` bound to this session/subnet/gateway. Verify exact
  labels/ID/name/options/IPAM and no peers before create, no peer before
  start, exactly the owned container ID + matching endpoint/IP/gateway
  during start/running, no peers after stop and cleanup. Unexpected
  observed peer/endpoint changes fail. This does not claim resistance
  to a malicious local daemon admin.

Container has one owned private mount at /data/play, no socket or host
mount, no privileged mode, no ports, no published Java or relay, no
host network, no extra caps, read-only container root, pinned local
Java21 image and `--pull=never`. Exact command is checked on inspect,
plus no nonempty proxy/secret/credential/JVM-option injection variables.
The Java command adds IPv4 stack preference, retaining native
`server-ip=127.0.0.1`, the same online-mode/enforce-secure-profile flags
and effective host check. On native WAITING, inspect actual namespace
/proc/net/tcp and /proc/net/tcp6 (only fixed read-only command): require
exactly one Java-port listener at IPv4 loopback, reject any observed
nonloopback TCP listener. No network/client login or relay probe is issued.

The only console input is one fixed `stop\n` after exact WAITING and
topology/listener proof. No whitelist add, no READY, no client handshake,
no report journal and no player account/credentials. Verify ordered native
WAITING, stopping server, all dimensions saved, clean exit, no actors,
unchanged exact mods/libraries, empty ops/whitelist and no player data.
Private raw log and inspect output never emitted; fixed summary includes
`egress_destination_filter=0`. Failure prints no invented success; only
the exact created container ID is removed. Caller may remove the
pre-created network only after verifying ownership and zero peers; this
helper never deletes it.

A successful smoke proves just actual effective-secure native WAITING
and clean stop, not READY or connection, not the Windows/Prism relay or
LAN safety, not gameplay or release. Separately test authentic player
admission and transport when available.

## Integration / tests

Use the after-#600 reviewed source and the prior smoke build helper,
including exact 10-station source/export provenance, host class roster
and native auth guards. Wire the additive module into a fresh exact
owned one-shot only after image, export, bridge and egress review;
do not re-arm the earlier network-none candidate.

    python3 -B lab/playable/unified/native/player/test_bridge_waiting.py

Pure synthetic tests cover expected network arguments, exact labels/ID,
peer and endpoint agreement, local-engine restriction, IPv4 only,
wrong gateway mode, ICC enabled, foreign peer, host network/ports,
proxy/JVM injection, listener wildcard/missing/duplicate and the
inert gate. No actual Docker/network/Java runtime has executed.
