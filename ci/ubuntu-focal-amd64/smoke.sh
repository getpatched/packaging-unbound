#!/usr/bin/env bash
set -euo pipefail

# Offline package installation skips the service's initial trust-anchor copy.
anchor=/var/lib/unbound/root.key
if [[ ! -e $anchor ]]; then
    install -o unbound -g unbound -m 0644 /usr/share/dns/root.key "$anchor"
fi
unbound-checkconf

here=$(cd "$(dirname "$0")" && pwd)
# The VM payload mirrors tests/ alongside the copied hooks.
root=$here
if [[ $here == */ci/ubuntu-focal-amd64 ]]; then root="$here/../.."; fi
check_zone() (
umask 077
dir=$(mktemp -d)
cleanup() {
    if [[ -n ${pid:-} ]]; then
        kill "$pid" 2>/dev/null || true
        wait "$pid" || true
    fi
    rm -rf "$dir"
}
trap cleanup EXIT
cd "$dir"
zone=fixture.example.org.
cp "$root/tests/fixtures/dnssec.zone" zone
ksk=$(ldns-keygen -a ECDSAP256SHA256 -k "$zone")
zsk=$(ldns-keygen -a ECDSAP256SHA256 "$zone")
ldns-signzone -f signed zone "$ksk" "$zsk"
ldns-verify-zone -k "$ksk.key" signed
# Preserve the signature while changing one address in the local fixture.
sed -i 's/192\.0\.2\.8$/192.0.2.9/' signed
chmod 711 "$dir"
# Exercise both direct trust and DS-to-DNSKEY matching in separate resolvers.
trust="$ksk.key"
if [[ $1 == ds ]]; then
    ldns-key2ds -n -2 "$ksk.key" >anchor.ds
    awk '$4 == "DS" && $7 == 2 { found=1 } END { exit !found }' anchor.ds
    trust=anchor.ds
fi
echo "Checking $1 trust anchor"
chmod 644 signed "$trust"
cat >resolver.conf <<EOF
server:
    interface: 127.0.0.1
    port: 15353
    chroot: ""
    username: "unbound"
    pidfile: ""
    directory: "$dir"
    use-syslog: no
    do-ip6: no
    module-config: "validator iterator"
    trust-anchor-file: "$dir/$trust"
auth-zone:
    name: "$zone"
    zonefile: "$dir/signed"
    for-downstream: no
    for-upstream: yes
EOF
unbound-checkconf "$dir/resolver.conf"
unbound -d -c "$dir/resolver.conf" &
pid=$!
query() {
    dig @127.0.0.1 -p 15353 +time=2 +tries=1 +dnssec +ignore +nocookie +noall +comments +answer "$@"
}
for attempt in {1..30}; do
    kill -0 "$pid"
    if query "good.$zone" A >/dev/null; then break; fi
    sleep 0.1
done
authenticated() {
    grep -Eq 'flags:.*[ ;]ad[ ;]' <<<"$1"
}
for mode in +notcp +tcp; do
    good=$(query "$mode" "good.$zone" A)
    grep -F 'status: NOERROR,' <<<"$good"
    authenticated "$good"
    test "$(awk '$4=="A" {print $5}' <<<"$good")" = 192.0.2.7

    missing=$(query "$mode" "missing.$zone" A)
    grep -F 'status: NXDOMAIN,' <<<"$missing"
    authenticated "$missing"

    raw=$(query "$mode" +cdflag "changed.$zone" A)
    test "$(awk '$4=="A" {print $5}' <<<"$raw")" = 192.0.2.9
    rejected=$(query "$mode" "changed.$zone" A)
    grep -F 'status: SERVFAIL,' <<<"$rejected"
    if authenticated "$rejected"; then exit 1; fi
    kill -0 "$pid"
done
)

check_zone dnskey
check_zone ds
