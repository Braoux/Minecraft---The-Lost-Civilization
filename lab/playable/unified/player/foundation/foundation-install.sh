#!/bin/sh
set -eux
test "$(dpkg --print-architecture)" = amd64
test "$JAVA_VERSION" = jdk-21.0.13.1+2
test "$(dpkg-query -W -f='${Version}' ca-certificates)" = 20261130ubuntu0.24.04.1
mkdir -m 0700 /tmp/tlc-foundation
cd /tmp/tlc-foundation
test -r /usr/share/keyrings/ubuntu-archive-keyring.gpg
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble/InRelease
printf "%s\n" "cdb2f31d809f589719a53c6ad15f255b27569c4059542ada282aaa21b8e164b0  noble-InRelease" | sha256sum --strict -c -
gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-InRelease
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-updates-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble-updates/InRelease
printf "%s\n" "94e614dbf7974b1e9826957011eddf84570f4dad681b1182dbaa4c3b31345d1f  noble-updates-InRelease" | sha256sum --strict -c -
gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-updates-InRelease
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-security-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble-security/InRelease
printf "%s\n" "a25b6ce52452f729025a06045ecbe9a1641c966f8e0797ea9c0b8ae92e077790  noble-security-InRelease" | sha256sum --strict -c -
gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-security-InRelease
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb
printf "%s\n" "57ebb378c59d2f9ef479bee0abc933c560878cc10e2c3af8e05d6fdb2ed63da4  libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb
printf "%s\n" "f2dbc60ff8cbc3a6b956c0b2f5c43cc5138294e3859ad435dd926bb2064b0a2f  libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb
printf "%s\n" "0c5aba8692e8c0367f0a9fa3ac47715771f078e6c82e4da1e8813fa4968958f4  libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o media-types_10.1.0_all.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/m/media-types/media-types_10.1.0_all.deb
printf "%s\n" "31bfb7eec55ab6d34a50ba995150e1498d4cb897714085d8025e330d3b529747  media-types_10.1.0_all.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o netbase_6.4_all.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/n/netbase/netbase_6.4_all.deb
printf "%s\n" "8cdbc9c3dca01e660759bf9d840f72e45ac72faf5d19ca1faecacaf6a60c1a87  netbase_6.4_all.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/python3_3.12.3-0ubuntu2.1_amd64.deb
printf "%s\n" "e691b9cc40841c41bbdc50bd794c876cb1b1801306ea27b06e9a1458180df1e9  python3_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3-minimal_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/python3-minimal_3.12.3-0ubuntu2.1_amd64.deb
printf "%s\n" "9ba5dd55cdcf6121c147dc5cb87403169b5933e3a56da0de57774f2ce819cf06  python3-minimal_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3.12_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/python3.12_3.12.3-1ubuntu0.19_amd64.deb
printf "%s\n" "c24a9c2ad1185acaaec0850920d8c99c15180bda1d61c7f70144c3533060e5a4  python3.12_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c -
curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb
printf "%s\n" "88a2a37ce8d1d0bbf3a55728ece8c93b79542b9cbcac267a5431d766075498cd  python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c -
dpkg-query -W -f='${db:Status-Abbrev}\t${Package}=${Version}\n' | awk '$1 == "ii" {print $2}' | LC_ALL=C sort > before
apt-get -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=- -y --no-install-recommends --no-download install /tmp/tlc-foundation/*.deb
dpkg-query -W -f='${db:Status-Abbrev}\t${Package}=${Version}\n' | awk '$1 == "ii" {print $2}' | LC_ALL=C sort > after
comm -23 before after > removed
test ! -s removed
comm -13 before after > added
printf '%s\n' 'libpython3-stdlib=3.12.3-0ubuntu2.1' 'libpython3.12-minimal=3.12.3-1ubuntu0.19' 'libpython3.12-stdlib=3.12.3-1ubuntu0.19' 'media-types=10.1.0' 'netbase=6.4' 'python3=3.12.3-0ubuntu2.1' 'python3-minimal=3.12.3-0ubuntu2.1' 'python3.12=3.12.3-1ubuntu0.19' 'python3.12-minimal=3.12.3-1ubuntu0.19' | LC_ALL=C sort > expected
cmp added expected
test "$(python3 --version)" = "Python 3.12.3"
test "$(javac -version 2>&1)" = "javac 21.0.13.1"
cd /
rm -rf /tmp/tlc-foundation
groupadd -g 10000 tlc
useradd -u 10000 -g 10000 -m tlc
mkdir -p /opt/tlc /data
chown tlc:tlc /opt/tlc /data
