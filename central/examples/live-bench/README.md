# Live bench

The union fails 223P SHACL because the two Pi configs differ: Worker Pi 1's points file reads `present-value` on six File objects, which have none (the station proxies read `file-size`), and it has no writable column, so value objects default to actuatable where the station proxies them read-only.
