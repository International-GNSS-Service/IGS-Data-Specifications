# Federation

_Many data centers, one contract_

Data centers implement a shared contract to the extent each chooses, advertise what they serve, and can verify that they hold the same data.

```{figure} figures/drill-down.svg
:name: fig-drill-down
:class: col-page-right
:alt: Two data centers compare a year of one station's observations. All months match except July; within July, all days except the 14th; then one hour, one constellation, one satellite, and one signal. Only that signal, satellite, and hour needs repair.
:width: 100%

Two data centers narrow a year of disagreement to one signal of one satellite in one hour, by comparing small summaries rather than data.
```

## 1. Today

The IGS has always been a federation: operational, regional, and global data centers, each with its own responsibilities, sharing data with one another. But each center has its own directory layout, naming, and access methods, so finding data means knowing where to look and how each center arranges it.

Centers mirror one another by copying files. Whether two centers hold the same content is assumed, or checked one file at a time, and a difference inside a file goes unnoticed. A center that wants to offer something new has no common way to do so without diverging from everyone else.

## 2. The Shift

**Roles stay; the mechanics change.** Data centers keep their roles and responsibilities. What changes is how they serve and share data.

**One contract, implemented in part.** Every product is served through the same API structure, defined by the [product schemas](canonical-schemas.md). A center implements the products and versions that fit its role and resources, and publishes which ones it supports, so clients and other centers can discover its capabilities rather than know them in advance. Partial implementation is expected, not a deviation.

**Holdings are verified, not assumed.** Two centers compare their [availability](discovery.md): a count and a fingerprint of the data in each bin. If a year matches, they are done. If not, they narrow down, month, day, hour, constellation, satellite, signal, until they find exactly what differs, without transferring any data to find it.

**Disagreements are resolved deliberately.** Automated synchronization never silently overwrites a center's holdings. When centers disagree, the original receiver data is the reference: the affected interval is rebuilt from it, or an operator chooses to trust a specific peer for it.

**Extensions without divergence.** Data centers and vendors can add their own products and fields in a reserved namespace. They are advertised like everything else, and nothing in the shared contract has to change to accommodate them.

## 3. Specified In

- [Web Services](../web_services/README.md): [Conformance](../web_services/conformance.md), [Routing](../web_services/routing.md), [Versioning](../web_services/versioning.md)
- [Synchronization Protocol](../sync-protocol.md)
- [Conventions: Vendor Identifiers](../conventions/vendor-identifiers.md)
