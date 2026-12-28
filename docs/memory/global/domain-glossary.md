---
summary: >-
  Canonical business terms of the Vivalar marketplace (order, customer,
  revenue measures, delay, review), kept in Portuguese as used in table names
  and on screen. Open when naming tables, columns or panel labels.
---

# Domain Glossary

Language of the Vivalar marketplace data. Canonical terms stay in Portuguese because the client, the tables and the panel use them; definitions are in English.

## Language

### Orders and people

**Pedido** (order):
One purchase, which may hold several items from several sellers.
_Avoid_: venda, transação

**Item de pedido** (order item):
One line of a pedido, with its own product, seller, price and freight.
_Avoid_: produto vendido

**Cliente** (customer):
A real person, identified by the person key and not by the code created on each pedido.
_Avoid_: código de cliente, comprador as a counting unit

**Vendedor** (seller):
A merchant of the marketplace, anonymized at the source.
_Avoid_: loja, fornecedor

**Prefixo de CEP** (postal code prefix):
First digits of the postal code, the only geography level available.
_Avoid_: CEP, endereço

### Money

**Receita de itens** (item revenue):
Sum of item prices, freight excluded.
_Avoid_: faturamento, receita without a qualifier

**Receita de frete** (freight revenue):
Sum of the freight charged on items.
_Avoid_: custo de frete

**Valor pago** (amount paid):
What the payment gateway recorded for a pedido. It is reconciled against item plus freight revenue and is not a synonym of receita.
_Avoid_: receita, faturamento

**Ticket médio** (average ticket):
Receita de itens divided by the number of pedidos.
_Avoid_: valor médio pago

### Delivery

**Prazo prometido** (promised date):
Estimated delivery date given to the buyer at checkout.
_Avoid_: data limite, SLA

**Data limite de postagem** (shipping deadline):
Date by which the vendedor must hand the pedido to the carrier.
_Avoid_: prazo de entrega

**Data de entrega** (delivery date):
When the buyer received the pedido.
_Avoid_: data de envio

**Atraso** (delay):
Days between data de entrega and prazo prometido, when positive.
_Avoid_: atraso de postagem

**Folga** (slack):
Days between prazo prometido and data de entrega, when delivery comes first.
_Avoid_: adiantamento

### Quality

**Avaliação** (review):
Score from 1 to 5 given by the buyer after delivery, with an optional comment.
_Avoid_: NPS, satisfação

**Conciliação** (reconciliation):
Comparison, per pedido, of valor pago with receita de itens plus receita de frete.
_Avoid_: ajuste

## Context map

Single context.
