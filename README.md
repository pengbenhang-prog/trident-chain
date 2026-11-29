# TRIDENT

**TRD — a chain built on the assumption that one algorithm will fail. It just refuses to assume which one.**

Most chains give every address a single key. That works until the mathematics behind that key stops working, and then every address on the chain stops working at the same time. TRIDENT makes one structural change: three keys per address, from three unrelated families of mathematics, and one verdict that requires all three.

---

## The three locks

| Lock | Scheme | Rests on | If this falls |
|---|---|---|---|
| 1 | ECDSA, secp256k1 | elliptic-curve discrete log | locks 2 and 3 still stand |
| 2 | ML-DSA-87 (FIPS 204, level 5) | module lattice LWE | locks 1 and 3 still stand |
| 3 | WOTS / Merkle over SHA-256 | one-wayness of a hash | all three fall |

Verification is a logical AND. There is no code path that accepts one signature, and no degraded path that accepts two. A forged transfer has to break three families of mathematics at once — not the weakest of the three.

The third lock exists for one specific afternoon: the afternoon the first two fall together. It uses no algebra at all. It needs nothing except that SHA-256 still resists inversion.

## What this is not

It is not "unbreakable". Nothing is, and a project that says so is inviting auditors to prove it wrong. This repository publishes the conditions that would end it:

1. **SHA-256 loses one-wayness.** The third lock dies with it, and nothing remains. This is not stopped by the three-lock design; it is stopped only by the hash.
2. **An implementation hands the key out.** Side channels, weak entropy, poisoned dependencies, cloned hardware. Mathematics intact, key gone.
3. **The custodian.** Once the asset sits with an intermediary that collects identity and obeys orders, what freezes it is paper, not cryptography.

Those three are written down in the whitepaper, not buried in an appendix.

## Ledger design

- Difficulty is a full **256-bit target**, not a count of leading zeros. Initial target 2^236, roughly one million attempts per block.
- Forks are decided by **cumulative work**, not height. A shorter, heavier chain beats a taller, lighter one.
- **Merkle root** over every block's transactions; double-SHA-256 header hash; parent-hash chain.
- **Account + nonce** replay protection, and an enforced one-time signature index per address: transfer number *n* must carry index *n*, and reuse is rejected by the node.
- State lives in **SQLite** with incremental writes, not a rewritten JSON blob.

## Issuance

Total supply **10^18 TRD**, smallest unit **1 tine = 10^-18 TRD** (total 10^36 tines). Epochs of 210,000 blocks, halving each epoch across forty epochs. One percent is set aside at genesis in a protocol account that no one can spend from and no one can send to.

Supply is not a slogan. Every block reward is recomputable from one formula, and three invariants are checked on every append:

1. sum of all balances = premine + every reward ever issued
2. coinbase amount = reward(height) + all fees in that block
3. no balance ever goes negative

## Keys on disk

Private keys are never stored in plaintext. A passphrase is stretched with **Argon2id** (256 MiB, t=4, p=4) into a 256-bit key, which encrypts the whole key set with **AES-256-GCM**; salt, parameters and nonce live in the file header. The hash lock's entire entropy is a 32-byte seed — back up one seed and the whole tree rebuilds deterministically.

## Run it locally

```
python trd_app.py
```

Miner console: `http://127.0.0.1:8899` · Wallet: `http://127.0.0.1:8900`. Both bind to loopback only. Mining starts on launch.

Requires Python 3.10+, `ecdsa`, `dilithium-py`, `cryptography`, `argon2-cffi`.

## Self-checks

```
python trd_crypto.py selftest     # 10 properties: triple sign, single-lock rejection, seed rebuild, capacity
python trd_chain.py               # genesis, three blocks, full audit
python trd_wallets.py             # 50 wallets, roundtrip sign/verify
```

Seven properties from the whitepaper are scripted in this repository. If any fails, the implementation does not match the document.

## Whitepaper

`WHITEPAPER.md` in this repository. Chinese edition ships as a Word file in the release folder.

## What this does not claim

No promise of price, no promise of adoption, no claim that three locks make the chain unbreakable. Three locks change one line in the risk table. The other lines are still there, and they are listed.
