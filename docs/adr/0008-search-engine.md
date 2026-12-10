# ADR 0008: Search Engine Options

## Title
Search Engine Options

## Authors
Jimmy

## Date
2023-02-20

## Status
Draft

## Participants
Jimmy

## Description
This ADR outlines the options for implementing a search engine for Bastionary.

## Options
### Option 1: Postgres
Use the built-in full-text search capabilities of Postgres.

### Option 2: Elasticsearch
Use Elasticsearch as a dedicated search engine.

### Option 3: MeiliSearch
Use MeiliSearch as a self-hosted search engine.

### Option 4: TypeSense
Use TypeSense as a dedicated search engine.

## Decision
We will use the built-in full-text search capabilities of Postgres for its simplicity and performance.
 
## Rationale
Using Postgres will allow us to take advantage of its built-in capabilities without added complexity or overhead. 

## Notes
This decision is subject to change based on further evaluation and testing.
