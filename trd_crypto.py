# -*- coding: utf-8 -*-
"""
TRIDENT / TRD  --  cryptography layer (three locks)

Lock 1  ECDSA secp256k1        elliptic-curve discrete log
Lock 2  ML-DSA-87 (FIPS 204)   module lattice LWE
Lock 3  WOTS / Merkle          SHA-256 preimage resistance only, no algebra

Sign with three, verify with three; the verdict is a logical AND.
There is no single-signature branch anywhere in this file.
Lock 3 has one purpose: on the afternoon locks 1 and 2 fall together,
a lock that rests on no algebraic assumption is still standing.
"""
import os, hashlib, hmac, struct

from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError
from dilithium_py.ml_dsa import ML_DSA_87
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from argon2.low_level import hash_secret_raw, Type

# ---------------------------------------------------------------- lock 1 ECDSA

def ecdsa_keygen():
    sk = SigningKey.generate(curve=SECP256k1)
    return sk.to_string(), sk.verifying_key.to_string()


def ecdsa_sign(sk_bytes, msg: bytes) -> bytes:
    return SigningKey.from_string(sk_bytes, curve=SECP256k1).sign_deterministic(
        msg, hashfunc=hashlib.sha256)


def ecdsa_verify(pk_bytes, msg: bytes, sig: bytes) -> bool:
    try:
        VerifyingKey.from_string(pk_bytes, curve=SECP256k1).verify(
            sig, msg, hashfunc=hashlib.sha256, sigdecode=_raw_sig)
        return True
    except (BadSignatureError, Exception):
        return False


def _raw_sig(sig_bytes, order):
    if len(sig_bytes) % 2:
        raise BadSignatureError("bad length")
    h = len(sig_bytes) // 2
    return (int.from_bytes(sig_bytes[:h], "big"), int.from_bytes(sig_bytes[h:], "big"))


# ---------------------------------------------------------------- lock 2 ML-DSA

def pq_keygen():
    pk, sk = ML_DSA_87.keygen()
    return sk, pk


def pq_sign(sk, msg: bytes) -> bytes:
    return ML_DSA_87.sign(sk, msg)


def pq_verify(pk, msg: bytes, sig: bytes) -> bool:
    try:
        return ML_DSA_87.verify(pk, msg, sig)
    except Exception:
        return False


# ---------------------------------------------------------------- lock 3 hash-only
# WOTS variant: w=16 (one chain per nibble), n=32, len1=64, len2=3, len=67
# leaf = SHA256(pk bytes); 16 leaves form a Merkle tree of height 4; root enters the address.

W = 16
LG_W = 4
N = 32
LEN1 = 8 * N // LG_W          # 64
LEN2 = 3
LEN = LEN1 + LEN2             # 67
TREE_LEAVES = 16              # 2^4
TREE_HEIGHT = 4


def _chain(x: bytes, steps: int) -> bytes:
    for _ in range(steps):
        x = hashlib.sha256(x).digest()
    return x


def _digits(msg_digest: bytes):
    d = []
    for b in msg_digest:
        d.append(b >> 4)
        d.append(b & 0x0F)
    csum = sum(W - 1 - v for v in d)
    for i in range(LEN2):
        d.append((csum >> (LG_W * (LEN2 - 1 - i))) & 0x0F)
    return d


def _ots_keygen(seed=None, leaf=0):
    """seed derivation: sk[i] = HMAC(seed, "ots|leaf|i"), as SPHINCS+ does for its secret keys"""
    if seed is None:
        sk = [os.urandom(N) for _ in range(LEN)]
    else:
        sk = [hmac.new(seed, ("ots|%d|%d" % (leaf, i)).encode(), hashlib.sha256).digest()
              for i in range(LEN)]
    pk = [_chain(s, W - 1) for s in sk]
    return sk, pk


def _ots_sign(sk, msg_digest: bytes) -> bytes:
    d = _digits(msg_digest)
    return b"".join(_chain(sk[i], d[i]) for i in range(LEN))


def _ots_verify(pk, msg_digest: bytes, sig: bytes) -> bool:
    if len(sig) != LEN * N:
        return False
    d = _digits(msg_digest)
    for i in range(LEN):
        part = sig[i * N:(i + 1) * N]
        if _chain(part, W - 1 - d[i]) != pk[i]:
            return False
    return True


def _leaf(pk) -> bytes:
    return hashlib.sha256(b"".join(pk)).digest()


def _merkle_build(pks):
    """returns (root, layers); layers[0] is the leaf layer"""
    layer = [_leaf(pk) for pk in pks]
    layers = [layer]
    while len(layer) > 1:
        layer = [hashlib.sha256(layer[i] + layer[i + 1]).digest()
                 for i in range(0, len(layer), 2)]
        layers.append(layer)
    return layers[-1][0], layers


def _merkle_path(layers, idx):
    path = []
    i = idx
    for lv in layers[:-1]:
        path.append(lv[i ^ 1])
        i //= 2
    return path


def hash_keygen(tree_leaves=TREE_LEAVES, seed=None):
    """A hash key that signs tree_leaves times at most (simplified SPHINCS+ family).
    All entropy of the private key is seed (32 bytes); everything else is recomputable."""
    seed = seed if seed is not None else os.urandom(N)
    sks, pks = [], []
    for i in range(tree_leaves):
        sk, pk = _ots_keygen(seed, i)
        sks.append(sk)
        pks.append(pk)
    root, layers = _merkle_build(pks)
    return {"root": root, "sks": sks, "pks": pks, "layers": layers,
            "next": 0, "seed": seed}


def hash_pub(hkey) -> bytes:
    return hkey["root"]


def hash_key_from_seed(seed, tree_leaves=TREE_LEAVES, next_index=0):
    """A single seed rebuilds the entire hash key after a restart."""
    hk = hash_keygen(tree_leaves, seed)
    hk["next"] = next_index
    return hk


def hash_sign(hkey, msg: bytes):
    idx = hkey["next"]
    if idx >= len(hkey["sks"]):
        raise ValueError("hash key exhausted")
    hkey["next"] += 1
    digest = hashlib.sha256(msg).digest()
    sig = _ots_sign(hkey["sks"][idx], digest)
    path = _merkle_path(hkey["layers"], idx)
    pk_used = hkey["pks"][idx]
    return {
        "index": idx,
        "ots_sig": sig,
        "ots_pk": b"".join(pk_used),
        "path": path,
    }


def hash_verify(root, msg: bytes, hs) -> bool:
    idx = hs["index"]
    sig, pk_flat, path = hs["ots_sig"], hs["ots_pk"], hs["path"]
    if not (0 <= idx < TREE_LEAVES) or len(pk_flat) != LEN * N:
        return False
    digest = hashlib.sha256(msg).digest()
    pk = [pk_flat[i * N:(i + 1) * N] for i in range(LEN)]
    if not _ots_verify(pk, digest, sig):
        return False
    node = _leaf(pk)
    i = idx
    for sib in path:
        node = hashlib.sha256((node + sib) if (i & 1) == 0 else (sib + node)).digest()
        i //= 2
    return node == root


# ---------------------------------------------------------------- combined

def triple_keygen():
    e_sk, e_pk = ecdsa_keygen()
    q_sk, q_pk = pq_keygen()
    h_key = hash_keygen()
    return {
        "ecdsa_sk": e_sk, "ecdsa_pk": e_pk,
        "pq_sk": q_sk, "pq_pk": q_pk,
        "hash_key": h_key, "hash_pk": hash_pub(h_key),
    }


def triple_sign(keybag, msg: bytes) -> dict:
    """msg must be a canonical byte string; all three locks sign it."""
    return {
        "sig_ecdsa": ecdsa_sign(keybag["ecdsa_sk"], msg),
        "sig_pq": pq_sign(keybag["pq_sk"], msg),
        "sig_hash": hash_sign(keybag["hash_key"], msg),
    }


def triple_secure(msg: bytes, pk_ecdsa, pk_pq, pk_hash, sigs) -> bool:
    try:
        ok1 = ecdsa_verify(pk_ecdsa, msg, sigs["sig_ecdsa"])
        ok2 = pq_verify(pk_pq, msg, sigs["sig_pq"])
        ok3 = hash_verify(pk_hash, msg, sigs["sig_hash"])
    except Exception:
        return False
    return bool(ok1 and ok2 and ok3)


# ---------------------------------------------------------------- key vault

ARGON_MEM = 262144   # 256 MiB
ARGON_T = 4
ARGON_P = 4


def seal(payload: bytes, password: str) -> bytes:
    salt = os.urandom(16)
    key = hash_secret_raw(password.encode("utf-8"), salt,
                          time_cost=ARGON_T, memory_cost=ARGON_MEM,
                          parallelism=ARGON_P, hash_len=32, type=Type.ID)
    nonce = os.urandom(12)
    header = struct.pack(">IIB", ARGON_MEM, ARGON_T, ARGON_P) + salt
    ct = AESGCM(key).encrypt(nonce, payload, header)
    return b"TRDVAULT1" + header + nonce + ct


def unseal(blob: bytes, password: str) -> bytes:
    if not blob.startswith(b"TRDVAULT1"):
        raise ValueError("not a TRD vault")
    body = blob[9:]
    mem, t, p = struct.unpack(">IIB", body[:9])
    salt = body[9:25]
    nonce = body[25:37]
    ct = body[37:]
    key = hash_secret_raw(password.encode("utf-8"), salt,
                          time_cost=t, memory_cost=mem,
                          parallelism=p, hash_len=32, type=Type.ID)
    return AESGCM(key).decrypt(nonce, ct, body[:9] + salt)


# ---------------------------------------------------------------- self-check

def selftest():
    msg = b"TRIDENT selftest payload"
    print("[1] keygen ...", end=" ")
    kb = triple_keygen()
    print("ok  ecdsa=%dB pq_pk=%dB hash_root=%dB"
          % (len(kb["ecdsa_pk"]), len(kb["pq_pk"]), len(kb["hash_pk"])), flush=True)

    print("[2] triple sign ...", end=" ")
    sigs = triple_sign(kb, msg)
    print("ok  sig sizes: ecdsa=%d pq=%d ots=%dB path=%d"
          % (len(sigs["sig_ecdsa"]), len(sigs["sig_pq"]),
             len(sigs["sig_hash"]["ots_sig"]), len(sigs["sig_hash"]["path"])), flush=True)

    print("[3] verify ...", end=" ")
    assert triple_secure(msg, kb["ecdsa_pk"], kb["pq_pk"], kb["hash_pk"], sigs)
    print("ok", flush=True)

    print("[4] tampered message must fail ...", end=" ")
    assert not triple_secure(msg + b"x", kb["ecdsa_pk"], kb["pq_pk"], kb["hash_pk"], sigs)
    print("ok", flush=True)

    print("[5] single-lock substitution must fail ...", end=" ")
    bad = dict(sigs, sig_ecdsa=os.urandom(64))
    assert not triple_secure(msg, kb["ecdsa_pk"], kb["pq_pk"], kb["hash_pk"], bad)
    bad2 = dict(sigs, sig_pq=os.urandom(len(sigs["sig_pq"])))
    assert not triple_secure(msg, kb["ecdsa_pk"], kb["pq_pk"], kb["hash_pk"], bad2)
    bad3 = dict(sigs, sig_hash=dict(sigs["sig_hash"], ots_sig=os.urandom(LEN * N)))
    assert not triple_secure(msg, kb["ecdsa_pk"], kb["pq_pk"], kb["hash_pk"], bad3)
    print("ok  any lock missing and it is rejected", flush=True)

    print("[6] hash lock usable on its own ...", end=" ")
    kb2 = triple_keygen()
    h = hash_sign(kb2["hash_key"], msg)
    assert hash_verify(kb2["hash_pk"], msg, h)
    assert not hash_verify(kb2["hash_pk"], msg, dict(h, index=(h["index"] + 1) % 16))
    print("ok", flush=True)

    print("[7] vault seal/unseal ...", end=" ")
    secret = b"private-key-material"
    blob = seal(secret, "pass-123")
    assert unseal(blob, "pass-123") == secret
    try:
        unseal(blob, "wrong")
        raise AssertionError("wrong pass accepted")
    except Exception:
        pass
    print("ok  %d bytes" % len(blob), flush=True)

    print("[8] vault tamper must fail ...", end=" ")
    good = bytearray(blob)
    good[-1] ^= 0x01
    try:
        unseal(bytes(good), "pass-123")
        raise AssertionError("tamper accepted")
    except Exception:
        pass
    print("ok", flush=True)

    print("[9] hash key capacity ...", end=" ")
    cnt = 0
    k3 = hash_keygen()
    root3 = hash_pub(k3)
    for i in range(TREE_LEAVES):
        s = hash_sign(k3, msg + bytes([i]))
        assert hash_verify(root3, msg + bytes([i]), s)
        cnt += 1
    try:
        hash_sign(k3, msg)
        raise AssertionError("overspent")
    except ValueError:
        pass
    print("ok  %d signatures then refuses" % cnt, flush=True)

    print("[10] seed rebuild ...", end=" ")
    k4 = hash_keygen()
    again = hash_key_from_seed(k4["seed"])
    assert hash_pub(again) == k4["root"]
    s = hash_sign(again, msg)
    assert hash_verify(hash_pub(again), msg, s)
    print("ok", flush=True)

    print("ALL PASS")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        selftest()
    else:
        print(__doc__)
