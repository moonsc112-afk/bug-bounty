// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// TEMPLATE: pairwise regression for a fix that must hold against the pre-fix build.
// Copy next to the target repo's tests, replace OLD/NEW with the real contract names and the
// scenario constants with the deployment's values, then run both pairs. The first test of each
// pair documents the defect; the second proves the fix. A fix is only accepted when the old test
// still shows the loss and the new one shows the preserved balance.
//
// Rules that keep the pairs honest:
// - Same actors, same amounts, same warps in both tests. Only the implementation changes.
// - Assert a balance or state delta, never just a revert. A revert-only v2 test can pass for the
//   wrong reason (e.g. a different validator rejecting the setup).
// - Run the v2 test against the old contract too, and confirm it fails; otherwise the pair proves
//   nothing about which build you are testing.
// - Keep the fork out of it when the fix is local arithmetic or state. Fork only when the claim
//   depends on live market state.
// - Capture the clock with `vm.getBlockTimestamp()` after a warp; a `block.timestamp` read spanning a
//   `vm.warp` is the stale-read lint and can silently move a deadline boundary in the harness.

import {Test} from "forge-std/Test.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {TargetOld} from "../../src/TargetOld.sol";
import {TargetNew} from "../../src/TargetNew.sol";

contract MockToken is ERC20 {
    constructor() ERC20("MOCK", "MOCK") {}
    function mint(address to, uint256 amount) external { _mint(to, amount); }
}

contract PairwiseRegressionTest is Test {
    MockToken token;
    address owner = makeAddr("owner");
    address actorA = makeAddr("actorA");
    address actorB = makeAddr("actorB");
    address user = makeAddr("user");

    function setUp() public {
        token = new MockToken();
    }

    function _old() internal returns (TargetOld) { /* TODO: deploy with the live params */ }
    function _new() internal returns (TargetNew) { /* TODO: deploy with the same params */ }

    // ---------------------------------------------------------------- pattern 1: dual interval

    function test_old_lateRequestLosesToSecondEvent() public {
        // deposit, first event, request one second past the safe deadline, second event,
        // assert the user's final balance is the reduced one.
    }

    function test_new_lateRequestKeepsFullBalance() public {
        // identical sequence against the fix; assert the full balance and that the second event
        // either reverts or takes zero.
    }

    // ---------------------------------------------------------------- pattern 3: stale actor

    function test_old_replacedActorStillExecutes() public {
        // open object as actor A, rotate to actor B, execute, assert the old object paid out.
    }

    function test_new_replacedActorObjectIsStale() public {
        // same rotation; expect the stale error, then permissionless cleanup, assert no payout.
    }

    // ---------------------------------------------------------------- pattern 5: single slot

    function test_old_twoStepRouteMissesDeadline() public {
        // partial request, mature, withdraw, request remainder, pass the external deadline,
        // assert the remainder is blocked or slashed.
    }

    function test_new_twoStepRouteFitsDeadline() public {
        // same route against the fix; assert the full amount leaves before the deadline.
    }
}
