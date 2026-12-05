// Copy to tests/unit/network/protocols/validators/shared/validators/ in a Trac MSB checkout.
// Green proof that the HTLC threshold is enforced by StateValidationSchema, not missing.
import test from 'brittle';

import PartialHtlcValidator from '../../../../../../../src/core/network/protocols/validators/shared/validators/PartialHtlcValidator.js';
import {addressToBuffer} from '../../../../../../../src/core/state/utils/address.js';
import {$TNK} from '../../../../../../../src/core/state/utils/balance.js';
import {uint8ToBuffer} from '../../../../../../../src/utils/buffer.js';
import {config} from '../../../../../../helpers/config.js';
import {createHtlcLockTransactionHash} from '../../../../../../helpers/htlcLock.js';
import {
    buildHtlcLockPayload,
    createNodeEntry,
    createState,
    getWalletSet,
} from '../../../../utils/sharedValidatorTestUtils.js';

function createValidState(maker, overrides = {}) {
    const state = createState({
        unsignedEntries: new Map([[maker.address, createNodeEntry({balance: $TNK(10n)})]]),
        getCurrentEpoch: async () => 10n,
        ...overrides
    });
    state.getCurrentEpochUnsigned ??= async () => state.getCurrentEpoch();
    return state;
}

test('PartialHtlcValidator rejects a lock with an unreachable cosigner threshold', async t => {
    const {requester: maker, validator, recipient: claimant, alternate: cosigner} = await getWalletSet();

    // The builder refuses this at build time. A malicious client can bypass the
    // builder, so build a valid maker-only lock and rewrite the fields directly.
    const payload = await buildHtlcLockPayload(maker, claimant.address);
    payload.hlo.ss = [maker.publicKey, cosigner.publicKey];
    payload.hlo.th = uint8ToBuffer(2);
    payload.hlo.cs = [];

    const tx = await createHtlcLockTransactionHash(
        config.networkId,
        addressToBuffer(maker.address, config.addressPrefix),
        payload.hlo
    );
    payload.hlo.tx = tx;
    payload.hlo.is = maker.sign(tx);

    let rejection = null;
    try {
        await new PartialHtlcValidator(createValidState(maker), validator.address, config).validate(payload);
    } catch (error) {
        rejection = error;
    }

    t.ok(rejection, 'validator must reject a threshold the supplied cosigner signatures cannot reach');
    t.comment('rejection: ' + (rejection ? (rejection.message || String(rejection)) : 'none'));
});
