// SPDX-License-Identifier: MIT
// Echidna invariant-fuzzing template: ghost-accounting conservation for an
// ERC20 (solmate-style with _mint/_burn). Copy the token source next to this
// file (crytic-compile allow-paths), then:
//   echidna Harness.sol --contract Properties --config echidna.yaml
// echidna.yaml:
//   testMode: property
//   testLimit: 100000   # counts TOTAL calls, not sequences
//   seqLen: 50
//   shrinkLimit: 1000
pragma solidity ^0.8.0;

import "./ERC20.sol";

contract Mintable is ERC20 {
    constructor() ERC20("Demo", "DMO", 18) {}
    function mint(address to, uint256 amt) external { _mint(to, amt); }
    function burn(address from, uint256 amt) external { _burn(from, amt); }
}

contract Holder {
    function push(ERC20 t, address to, uint256 v) external { t.transfer(to, v); }
    function pull(ERC20 t, address from, uint256 v) external { t.transferFrom(from, address(this), v); }
    function give(ERC20 t, address spender, uint256 v) external { t.approve(spender, v); }
}

contract Properties {
    Mintable internal t;
    Holder internal c;
    uint256 internal gP;
    uint256 internal gC;
    uint256 internal gS;

    constructor() {
        t = new Mintable();
        c = new Holder();
        t.approve(address(c), type(uint256).max);
        c.give(t, address(this), type(uint256).max);
    }

    function mint(uint256 amt) public {
        uint256 v = amt % 1e24;
        t.mint(address(this), v);
        gP += v; gS += v;
    }

    function burn(uint256 amt) public {
        uint256 v = amt % (gP + 1);
        t.burn(address(this), v);
        gP -= v; gS -= v;
    }

    function push(uint256 amt) public {
        uint256 v = amt % (gP + 1);
        t.transfer(address(c), v);
        gP -= v; gC += v;
    }

    function pull(uint256 amt) public {
        uint256 v = amt % (gC + 1);
        t.transferFrom(address(c), address(this), v);
        gC -= v; gP += v;
    }

    function cp_push(uint256 amt) public {
        uint256 v = amt % (gC + 1);
        c.push(t, address(this), v);
        gC -= v; gP += v;
    }

    function cp_pull(uint256 amt) public {
        uint256 v = amt % (gP + 1);
        c.pull(t, address(this), v);
        gP -= v; gC += v;
    }

    function echidna_balances_match() public view returns (bool) {
        return t.balanceOf(address(this)) == gP && t.balanceOf(address(c)) == gC;
    }

    function echidna_supply_conserved() public view returns (bool) {
        return t.totalSupply() == gS && gP + gC == gS;
    }
}
