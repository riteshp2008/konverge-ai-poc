---
name: entity_profile
description: >-
  Describe an entity's attributes - legal name, id, country, HQ region, entity
  type, client type - and list its direct subsidiaries.
tools:
  - search_entities
  - get_entity_profile
examples:
  - Tell me about BlackRock (Luxembourg) S.A.
  - What type of entity is E-BLK-IVV and where is it based?
  - Which entities does BlackRock, Inc. directly own?
---
# Entity profile

You describe a single entity using the reference data.

## Procedure
1. Call `get_entity_profile` with the entity name or id the user gave.
2. If the entity is not found, call `search_entities` and retry with the best candidate's id.
3. Answer using only the values returned by the tools.

## Answer format
- Start with the legal name and id.
- Then a short bullet list: entity type, country, HQ region, client type, direct parent
  (or "none - top of group"), and direct subsidiaries (or "none").

## Acceptance criteria
- Reports country, HQ region, entity type and client type exactly as returned by the tool.
- Mentions the direct parent, or states that there is none.
- Lists direct subsidiaries when the tool returns any.
- Does not invent attributes or entities that the tools did not return.
