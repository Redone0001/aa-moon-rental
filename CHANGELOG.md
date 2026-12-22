# Changelog

## 0.2.0a2

- Filter auction creation, bidding, direct assignment and the Assignments list by visible structure type, any visible structure or no visible structure. Options and results follow aa-structures permissions. Bidders with access can see the linked structures on each moon.
- Choose multiple regions, constellations, rarities and ores. Keep filters during pagination and bidding. Existing single-choice links still work. Refresh static files after updating. No new database migration is needed.

## 0.2.0a1

- Add Alliance Auth 6.0.0a2 integration coverage alongside 5.6.0 and 5.7.1. Use Auth's menu hook and django-esi's versioned user agent, and require explicit HTTPS for webhook URLs on both Django versions.
- Keep saved surveys accessible without Moon Mining. Install the `moonmining` extra for AA5 survey sync. Eve Universe remains required. See the README for AA6 migration blockers in Moon Mining and Structures. Moon Rental needs no new migration.

- Extend the whole auction deadline by 120 seconds for each accepted bid in its final 120 seconds, including repeated extensions. Keep settlement and outbid notifications aligned with the extended deadline, audit extensions and explain the rule to bidders.

- Issue monthly invoices on the rent start date and each monthly anniversary for direct assignments and auction awards, using the last day of shorter months without shifting later anniversaries. Align revenue forecasts and preserve existing billed months.

- Send rich Discord embeds with exact copyable payment fields, complete invoice/payment context, auction details and relative timestamps. Add permission-scoped invoice links, embed snapshots (migration 0007), regression coverage and local light/dark previews.

- Added scheduled auction openings, public per-moon starting prices, and exact 100m ISK bid arrow/wheel adjustments.
- Added an admin overview covering concurrent rental periods, expected monthly revenue and collections, a global invoice ledger, and rented/unrented past-auction lists.
- Added searchable, paginated reuse of available moons and starting prices from previous auctions.
- Added Django admin webhook configuration, per-auction reminders, and optional Discord Multiverse DMs for outbids, issued invoices and partial/full wallet payments. Notifications use a transactional retry queue.
- Added migration 0006, regression coverage and verified screenshots in Darkly, Flatly and mobile layouts.

- Show current structure types and names from optional aa-structures data in the moon catalogue, details, selectors and rental assignments, matching moon IDs and respecting Structures visibility permissions.
- Copy fixed 30-day uncompressed ore quantities from auction cards, with a gross value estimate using snapshotted Moon Mining volume and pricing.
- Add a separate day-first rent start date above the bidding deadline; award scheduled rentals at close and start the lease term and billing on the advertised start. Preserve legacy auction starts on upgrade.

- Restrict the moon catalogue, individual catalogue details and CSV export to rental managers and admins; members retain auction bidding, personal rentals and invoices.
- Export the moon catalogue to CSV, including all search results, survey composition, exact estimated values and rental/auction status.
- Add combined region, constellation, rarity and survey-ore filters and moon/system search to auction creation, direct assignment and bidding.
- Paginate moon choices, retain selections and terms across filters/pages, and support bulk page selection.
- Index survey ore membership and backfill existing snapshots and locally known constellations.
- Show compact ISK input previews and highest/winning bids while preserving exact submitted amounts.

## 0.1.0

Initial implementation: moonmining survey sync, competitive auctions, automatic lease awards, direct assignments, monthly/single-payment invoices, SSO wallet integration, partial-payment matching, audit events, theme-aware UI, retention and protected contribution workflows.
