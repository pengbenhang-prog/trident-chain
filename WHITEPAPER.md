# TRIDENT — Technical Whitepaper

**Version 1.0 · TRD**

Every parameter and rejection rule below is published. Where this text and the code disagree, the code is correct.

---

## Abstract

Bitcoin got one thing exactly right: a transfer of value needs no institution to nod. It simplified another: one key per address. For forty years that key has come from the same family of mathematics, so "signature security" came to be treated as a single idea.

TRIDENT changes exactly one structural decision, and it rewrites the risk table. Every address holds three keys from three unrelated mathematical families — discrete logarithms on an elliptic curve, a lattice problem, and the one-wayness of a hash. Every transfer is signed by all three and verified by all three.

The second change is where supply comes from: 10^18 TRD total, 10^-18 smallest unit, forty halving epochs, every reward recomputable from one formula.

The third change is the ledger: difficulty as a full 256-bit target, forks decided by cumulative work, one-time signature indices enforced rather than advised.

## 1 What this document answers

It does not answer "TRIDENT is unbreakable". Nobody has standing to say that, and saying it only invites auditors to the door.

It answers four checkable questions. When one family of mathematics falls, does the chain still stand? Can total supply be independently reconciled? What form do private keys take on disk, and how much leakage is fatal? Under what conditions does the chain stop?

The first three are answered in Sections 3, 6 and 7. The fourth in Sections 9 and 10.

## 2 Three assumptions everyone makes

**One key is enough.** A single-signature chain assumes the algorithm stays safe for the visible future — a premise that holds only while the attacker has classical power. Give the attacker a fault-tolerant machine running Shor and curves and RSA leave on the same afternoon, with no second lock to take over.

**Difficulty is decoration.** "Four leading zeros" means one block every sixteen attempts. It cannot adapt to hash rate and cannot compare two forks. Work in that form is ceremony.

**Networking can be added later.** A single-process chain has no broadcast, no orphans, no reorganisation. It has never handled the most ordinary event in a real network: two honest nodes producing a block at the same moment.

## 3 The three locks

### 3.1 Lock one: elliptic curve

ECDSA over secp256k1 with deterministic nonces in the spirit of RFC 6979, which removes the key-leakage accidents caused by nonce reuse. 64-byte signatures, same curve as Bitcoin, so existing tooling interoperates. Its weakness: it rests on the discrete logarithm problem, which does not survive a fault-tolerant quantum machine.

### 3.2 Lock two: lattices

ML-DSA-87, the highest level of FIPS 204. Public key 2592 bytes, private key 4896 bytes, signature 4627 bytes. It rests on learning-with-errors over module lattices, sharing no structure with curves. Shor does not make lattice problems easier. Its weakness: if a sieve or algebraic breakthrough solves the lattice problem, this lock is gone.

### 3.3 Lock three: hashes only

No algebraic structure at all — only iterated SHA-256, in a WOTS variant with Merkle authentication. The digest splits into 67 chunks, each owning a 16-step hash chain; the private key is the chain start, the public key the chain end. Sixteen key sets form a Merkle tree of height four, and the root enters the address.

Its security rests on one thing: given a hash value, you cannot recover its preimage. It does not depend on discrete logarithms, on lattices, or on anything that "algorithmic breakthrough" can plausibly reach. This is the most important sentence in the design: on the afternoon the first two locks fall together, a third is still standing, and all it needs is that SHA-256 still resists inversion.

The cost, stated plainly: one hash key signs at most sixteen times. That is not a defect, it is the definition of a one-time signature. The protocol turns it into a hard rule — the chain records the index an address has spent, and a transfer must carry exactly the next index. Reuse is rejected.

### 3.4 One AND, never an OR

The verdict is a logical AND. No branch accepts one lock; no path accepts two. An attacker must break three families at once, not the easiest of them. The price is size: about 9.1 KB per transaction, roughly a hundred times a single-signature chain — paid deliberately.

### 3.5 Single-point failure matrix

| Broken primitive | Lock 1 | Lock 2 | Lock 3 | Outcome |
|---|---|---|---|---|
| Elliptic-curve DL | fails | holds | holds | transfers still work |
| Lattice problem | holds | fails | holds | transfers still work |
| SHA-256 one-wayness | holds | holds | fails | all three fail |
| Implementation side channel | maybe | maybe | maybe | implementation, not algorithmic |
| Custodian or key storage | n/a | n/a | n/a | outside cryptography |

## 4 Addresses

An address is computed from all three public keys: prefix, curve public key, lattice public key and hash tree root are concatenated; the first 24 bytes of SHA-256 are taken; one checksum byte is appended; the result is Base32 encoded and prefixed, 44 characters.

No one can impersonate an address by observing only one of its public keys, and as long as the concatenation order is fixed, a future replacement of one lock can keep the same address space.

## 5 The ledger

### 5.1 Block header

| Field | Size | Meaning |
|---|---|---|
| version | integer | protocol version, currently 1 |
| height | integer | block height, genesis 0 |
| prev | 64 chars | parent hash |
| merkle | 64 chars | merkle root |
| ts | integer | timestamp, seconds |
| target | 64 chars | work target, hex |
| nonce | integer | work nonce |
| miner | 44 chars | reward address |

The block carries no signature of its own, as with Bitcoin: a block is constrained by work, parent hash and merkle root, not by whoever produced it. Signature weight sits entirely in the transaction layer.

### 5.2 Hash chain and merkle root

Block hash is double SHA-256 of the header byte string, with an order identical on every node. The merkle root folds transaction hashes pairwise, duplicating the last on an odd count.

### 5.3 Work: a 256-bit target

Difficulty is a full target, not a count of zeros. The rule: the integer value of the block hash must be less than the target. The target is 2^256 divided by a difficulty factor, so "attempts on average" is computable rather than guessable. Initial target 2^236, about one million attempts per block — a few seconds at the throughput of the shipped single-threaded Python implementation.

### 5.4 Retargeting

Every twenty blocks, by the ratio of actual to ideal elapsed time, clamped between one quarter and four times. Both timestamps and targets live in headers, so any node recomputes the same retarget from zero.

### 5.5 Forks and cumulative work

Blocks that do not attach wait in an orphan pool until their parent arrives. Two candidate chains are compared by cumulative work — the sum of the reciprocal of each target — and the heavier wins. Equal heights are not resolved by arrival order. This lets a shorter but heavier chain beat a taller but lighter one, and remains consistent when hash rate fluctuates.

## 6 Issuance

Total 10^18 TRD; smallest unit the tine, 10^-18 TRD; all balances integer tines; total 10^36 tines. Keeping supply at a meaningful magnitude, rather than an astronomical 10^80 that cannot price anything, is deliberate: a ledger with no sense of a ceiling loses the anchor that makes a unit discussable in price terms.

One epoch is 210,000 blocks. The per-block reward in epoch *e* is the mineable total divided by 2^(e+1) and by the epoch length. After epoch forty, zero.

| Epoch | First block | Reward per block (TRD) | Epoch total (TRD) |
|---|---|---|---|
| 0 | 1 | 2.357 ×10^12 | 4.950 ×10^17 |
| 1 | 210001 | 1.179 ×10^12 | 2.475 ×10^17 |
| 2 | 420001 | 5.893 ×10^11 | 1.238 ×10^17 |
| 3 | 630001 | 2.946 ×10^11 | 6.188 ×10^16 |
| 10 | 2100001 | 2.302 ×10^9 | 4.834 ×10^14 |
| 39 | 8190001 | 4.293 ×10^3 | 9.015 ×10^8 |

One percent is set aside at genesis in a protocol account whose address format differs from a normal address. No one can send to it, no one can spend from it; it exists only to give the supply equation a complete other side.

Three invariants are checked on every append and recomputed in a full audit:

1. sum of balances = premine + every reward issued
2. coinbase = reward(height) + all fees in the block
3. no balance ever becomes negative

## 7 Wallet

A wallet file holds the curve private key, the lattice private key, and a 32-byte hash seed. The seed is all the entropy of the hash key: every 32-byte start point of the sixteen one-time keys derives from it with a keyed hash, so one seed rebuilds the whole tree deterministically and the address never changes with hardware.

Keys on disk are never plaintext. A passphrase is stretched with Argon2id (256 MiB, t=4, p=4) into a 256-bit key that encrypts the set with AES-256-GCM; salt, parameters and nonce live in the header, and a modified header causes failure rather than silent downgrade.

The automatic unlock passphrase on this machine is a program constant, because the requirement is that a double-click must work. Its boundary: it stops someone walking away with the file; it does not stop another user on the same machine running the same program.

## 8 Network

Nodes exchange greeting with the tip, blocks, and transactions. An incoming block is structurally checked, its work checked, then its cumulative work compared with the local tip. Unattached blocks enter the orphan pool and splice automatically when the parent arrives. Throughput is not the point; the point is that simultaneous blocks become something the chain has handled.

## 9 Threat model: thirteen doors

| Attack surface | What breaks | Verdict |
|---|---|---|
| 1 Fault-tolerant quantum machine | curves, RSA, finite fields | curve part of locks 1 and 2 falls; lattice and hash locks remain |
| 2 Lattice problem solved | module lattices | lock 2 falls; locks 1 and 3 remain |
| 3 Grover-style speedup | symmetric bit-strength | SHA-256 drops to ~128 bits; still infeasible |
| 4 SHA-256 preimage or collision broken | chain, merkle, address, work | all three locks fail |
| 5 Runnable P=NP construction | every primitive | even hashes fail |
| 6 Faster factoring | RSA and some curves | no effect: no RSA here |
| 7 Zero-knowledge stack broken | SNARKs, trusted setup | no effect: no ZK protects assets here |
| 8 Threshold / MPC failure | share reconstruction | no effect: no shared single key here |
| 9 Practical side channels | timing, power, EM, faults | math intact, key handed out |
| 10 Broken randomness | weak entropy, clones | keys from that source fail retroactively |
| 11 Supply-chain poisoning | dependencies, compilers, firmware | audited code ≠ running binary |
| 12 Trust anchors collapse | certs, DNS, routing | independent of key length |
| 13 Custodians and legal pressure | exchanges, seizure | outside cryptography |

Read downward: thirteen collapse into two questions — is the primitive broken, or is the custodian broken. The first is answered by locks two and three; the second only by where keys live.

## 10 Where it falls

Three conditions would stop this chain.

**A hash function losing one-wayness.** The third lock's entire security rests there. If SHA-256 preimages become recoverable, chain, merkle roots, addresses and work fail together, and no lock remains. That is not stopped by the three-lock structure; only by the strength of the hash.

**An implementation handing out the key.** Side channels, weak randomness, poisoned dependencies, cloned hardware. Resistance of a three-lock design equals the weakest of its three implementations.

**The custodian.** Once an asset sits with an intermediary that collects identity and obeys orders, what freezes it is paper.

So this document says a division of labour, not a slogan: which risks the third lock catches, which separation and custody catch, which the protocol cannot answer.

## 11 Parameters

| Parameter | Value |
|---|---|
| Name / ticker | TRIDENT / TRD |
| Total supply | 10^18 TRD (10^36 tine) |
| Smallest unit | 1 tine = 10^-18 TRD |
| Premine | 1% (protocol account, unspendable) |
| Epoch length | 210,000 blocks |
| Epoch cap | 40, then zero |
| Target block interval | 30 s |
| Retarget window | 20 blocks |
| Retarget clamp | 1/4 to 4× |
| Initial target | 2^236 |
| Transactions per block | 64 |
| Signature set | ECDSA secp256k1 + ML-DSA-87 + WOTS/Merkle |
| One-time key capacity | 16 signatures |
| Address length | 44 chars (Base32) |
| Key sealing | Argon2id (256 MiB/t=4/p=4) + AES-256-GCM |

## Appendix A Glossary

| Term | Meaning |
|---|---|
| tine | smallest unit, 10^-18 TRD |
| epoch | one halving period, 210,000 blocks |
| work | integer reciprocal of a target |
| coinbase | first transaction, issues the reward, unsigned |
| one-time signature | a key signs once; the third lock is of this kind |
| cumulative work | sum of per-block work along a chain |
| orphan pool | blocks awaiting a parent |

## Appendix B What you can check

Seven properties can be verified from this repository without trusting the paper: single-signature substitution is rejected; any message byte change fails; the same seed rebuilds the same root; a seventeenth signature raises an error; audit balances equal premine plus rewards; every block hash is under its target; coinbase equals reward plus fees. All seven exist as scripted self-checks.
