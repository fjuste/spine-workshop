---
id: 2026-12-28-latest-answer-score-per-order
date: 2026-12-28
title: The latest answer is the score of an order
summary: fato_avaliacao has one row per review_id and order; the valid score of an order is its latest answer, whatever the order status.
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
superseded_by:
---

**Context:** The pilot decided this on behalf of the client on 2026-12-28, from `docs/perfil-bronze.md`; client text in `docs/definicoes.md`. 99,224 rows cover 98,673 orders. 547 orders have several reviews, 202 of them with different scores. 789 `review_id` values appear in more than one order. The pair `review_id` and order is unique.

**Decision:** `fato_avaliacao` has one row per `review_id` and order. The valid score of an order is the one with the greatest answer timestamp, marked in `fato_avaliacao.avaliacao_valida`. The mean score counts every reviewed order in the window, whatever the status.

**Why:** The latest answer is the buyer's final opinion, and it reproduces annex G. No order has a tie on the answer timestamp.

**Alternatives considered:** Latest creation date: ties in 156 orders. Earliest answer: ignores the final opinion. Every review: an order with two answers weighs twice. Sales orders only: the mean would be 4.12 instead of 4.09 and would drop the 1,149 reviewed orders in the window that were canceled or unavailable (pilot kept them, 2026-12-28).

**Consequences:** 551 older reviews are kept but not counted. 768 orders have no review and stay out of the mean. `review_id` alone is never a key. The mean is 4.09 under all four rules, so the choice changes the score of single orders, not the total.
