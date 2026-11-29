// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title TRIDENT Anchor Registry
/// @notice A minimal, permissionless proof-of-existence registry.
///         It stores hashes, not value. No token, no transfer, no custodian.
/// @dev    Anyone may submit. Anchors are append-only and cannot be edited.
contract TRIDENTAnchor {
    struct Anchor {
        bytes32 root;
        string  note;
        uint64  height;
        bytes32 blockHash;
        address submitter;
        uint64  timestamp;
    }

    Anchor[] private _anchors;
    mapping(bytes32 => bool) public seen;

    event Anchored(
        uint256 indexed id,
        bytes32 indexed root,
        uint64  height,
        address indexed submitter,
        string  note
    );

    function anchor(
        bytes32 root_,
        string calldata note_,
        uint64  height_,
        bytes32 blockHash_
    ) external returns (uint256 id) {
        require(root_ != bytes32(0), "empty root");
        require(!seen[root_], "already anchored");
        seen[root_] = true;
        _anchors.push(Anchor({
            root: root_,
            note: note_,
            height: height_,
            blockHash: blockHash_,
            submitter: msg.sender,
            timestamp: uint64(block.timestamp)
        }));
        id = _anchors.length - 1;
        emit Anchored(id, root_, height_, msg.sender, note_);
    }

    function count() external view returns (uint256) { return _anchors.length; }

    function get(uint256 i) external view returns (Anchor memory) {
        return _anchors[i];
    }

    /// Convenience: submit the exact payload used in btc_op_return.txt
    function anchorPayload(bytes calldata payload_) external returns (uint256) {
        bytes32 r = keccak256(payload_);
        require(r != bytes32(0) && !seen[r], "empty/duplicate");
        seen[r] = true;
        _anchors.push(Anchor({
            root: r, note: "TRD1 payload", height: 0,
            blockHash: bytes32(0), submitter: msg.sender,
            timestamp: uint64(block.timestamp)
        }));
        uint256 id = _anchors.length - 1;
        emit Anchored(id, r, 0, msg.sender, "TRD1 payload");
        return id;
    }
}
