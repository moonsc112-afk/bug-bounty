// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ETHVault {
    mapping(address => uint256) public balances;
    address public owner;

    constructor() { owner = msg.sender; }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "insufficient");
        balances[msg.sender] -= amount;
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "transfer failed");
    }

    function setFee(uint256 newFee) external {
        require(msg.sender == owner, "not owner");
    }
}
