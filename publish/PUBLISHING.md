# TRIDENT · Public-Network Publishing Pack

This directory contains **standard, ready-to-submit artifacts** for publishing
TRIDENT's existence proof to public networks. Nothing here has been broadcast,
deployed, minted or sold. No private key or funds were used.

## What actually happened (real, verifiable)

1. **Bitcoin timestamp (OpenTimestamps).** The SHA-256 of
   `proofs/PUBLISH_STATEMENT.txt` was submitted to three public OTS calendar
   servers. Status: `calendar_pending` — accepted and aggregated, awaiting the
   next Bitcoin block. See `proofs/ots_status.json`.
2. **This repository.** Code, whitepapers, anchor payloads and the gallery are public.
3. **A hosted gallery** (web3-style presentation page, self-contained, no external assets).

## What is provided but NOT submitted

| Artifact | Standard | Meaning |
|---|---|---|
| `btc_op_return.txt` | Bitcoin OP_RETURN script (66 B) | Data-only, provably unspendable |
| `evm_calldata.txt` | EVM tx `data` field + ABI call | Any EVM chain |
| `contracts/TRIDENTAnchor.sol` | Solidity ^0.8.20 | Permissionless proof-of-existence registry |
| `nft/metadata.json` | ERC-721 / OpenSea | Genesis proof-of-existence NFT metadata |
| `anchor.json` / `manifest.json` | JSON + SHA-256 | Offline self-verification |

## Verify offline

```bash
python trd_publish.py verify     # all 7 artifacts, SHA-256 match
python trd_publish.py show       # anchored payload
python trd_ots.py verify         # .ots digest == statement digest
python trd_ots.py info           # proof tree (3 calendar attestations)
python trd_ots.py upgrade        # after next BTC block
```

## Deployment status (2026-11-29)

- **Public gallery (LIVE):** `https://trident-genesis-gallery.app.workbuddy.host/?sharecode=JMYOQC7ZPJ`
  A self-contained, web3-style presentation page (inline SVG, no external assets).
- **Publishing pack on the same host:** `/publish/` mirrors this directory.
  The `dist/` folder is served as `/publish/bundle/` because the hosting
  deployer excludes directories named `dist` as build output. Paths written
  inside `manifest.json` and `PUBLISH_STATEMENT.txt` still say `dist/` — those
  describe the local / GitHub layout, not the hosted copy.
- **GitHub: pushed.** Correction to an earlier note in this file: the earlier
  `403 Resource not accessible by integration` came from a local gateway token
  path, not from the account. The bound GitHub connector does write — the same
  credentials created a new repository and committed files in this session.
  This pack is now committed under `publish/` in `pengbenhang-prog/trident-chain`
  (branch `main`): `anchor.json`, `btc_op_return.txt`, `evm_calldata.txt`,
  `manifest.json`, `contracts/TRIDENTAnchor.sol`,
  `proofs/PUBLISH_STATEMENT.txt`, `proofs/ots_status.json` and this file.
  The binaries (`.png`) and the 26 KB gallery page are served from the live site
  rather than committed here; the text artifacts above are byte-identical to
  the files the manifest hashes.
- **OpenTimestamps:** still `calendar_pending` with 3 calendar attestations
  (alice / bob / finney). Re-run `python trd_ots.py upgrade` after the next
  Bitcoin block; the `.ots` file is unchanged, so no re-timestamp is needed.

No BTC/EVM transaction was broadcast, no contract deployed, no NFT minted.

## Boundary

This is a **proof of existence**, not a currency, not a token offering, not an
investment, not a trade. The chain is a local research implementation; its units
have no price and no liquidity. Virtual-currency business activity and RWA
tokenisation are outside the permitted scope in some jurisdictions — technical
feasibility does not imply legal feasibility. No "unbreakable" claim is made: if
SHA-256 one-wayness fails, all three signature families fall together. The design
buys migration time, not absolute security.
