# Optional reference failover

Enable with FRITZBOX_REFERENCE_FAILOVER=true.

Disabled by default.

The preferred reference is selected whenever available.
Otherwise, the lowest observed active MAC is selected.

Incomplete mesh snapshots remain rejected.

Reference-relative TX/RX measurements must not be compared
across different reference identities without normalization.

No physical network or router settings are changed.
Automatic runtime validation remains pending.
