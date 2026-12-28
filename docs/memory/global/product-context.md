---
summary: >-
  Why Vivalar needs one data source, the conflicting revenue and customer
  counts, how the panel tabs answer each team, UX rules and unplanned
  opportunities. Open before panel work or a definitions discussion.
---

# Product Context

## Why does this project exist?
Vivalar grew with data spread over five systems that do not talk (orders, payment gateway, reviews, registries, geolocation). Each area extracts its own CSVs and builds its own truth, so monthly meetings argue about spreadsheets instead of decisions.

## Problems it solves
- "How much did we sell" has five answers on the same base (PRD 2.2): items delivered R$ 13.22M; items, all orders R$ 13.59M; items + freight R$ 15.84M; paid at gateway R$ 16.01M; and R$ 20.31M, an engineering error from joining items directly to payments.
- Customers are counted by a code born on each order (99,441 codes for 96,096 people), so nobody seems to buy twice.
- Nobody can trace which definition a given number used.

## How it should work (high-level view)
`uv run python run.py` rebuilds everything and writes `painel/index.html`, which opens straight in a browser.

| Tab | Team and question |
|---|---|
| Vendas | Sales: revenue and average ticket by category and month |
| Clientes e vendedores | Board: who buys, from where, where sellers are |
| Logística | Operations: how much of the delivery promise is kept, by state and month |
| Qualidade | Customer service: how the review score varies with delay |
| Confiabilidade | Everyone: definitions, reconciliation, check results, table profile, load date |

Payment methods (board) live in Vendas. Tables per tab: PRD 5. Filters apply per block; a block that cannot answer a filter says so on screen.

## User Experience (UX Goals)
- On-screen text in Portuguese, Brazilian number format, abbreviated on cards with the full value on hover.
- Each screen answers one question; at most 4 cards per tab; one highlight color.
- Every element comes from data: no greeting, filler, dead button or invented list.
- Light and dark themes, one column on small screens, contrast 4.5:1, keyboard focus, 40 px targets.
- Delay versus score is described as association, never as cause.
- Visual tokens, layout and chart rules: PRD 5.1.

## Reference products
- No named product or URL; the pilot confirmed PRD 5.1 as the only reference: a current, clean SaaS dashboard and an admin template with top brand bar and horizontal menu. Copy: whitespace, one obvious main number. Avoid: imitating the logo, colors or pieces of any real retail chain.

## Known Opportunities (unplanned)
- Feed a corporate BI tool from gold Parquet: same output contract, no pipeline change. Hint: `data/gold/`.
- Expose delivery slack (promised 24.4 days against 12.5 real) as a talking point with operations: a loose promise hides real delay. Hint: `gold_entrega_promessa`.
- Offline base map: maps are the only part of the panel that needs internet. Hint: `pipeline/painel.py`.
