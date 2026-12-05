// Copy to tests/unit/state/apply/penalty/ in a Trac MSB checkout.
// Green negative control: separate Autobase batches self-penalize the malformed writer.
import test from 'brittle';
import b4a from 'b4a';

import nodeEntryUtils from '../../../../../src/core/state/utils/nodeEntry.js';
import {eventFlush} from '../../../../helpers/autobaseTestHelpers.js';
import {initializeBalances, whitelistAddress} from '../common/commonScenarioHelper.js';
import {promotePeerToWriter} from '../addWriter/addWriterScenarioHelpers.js';
import {setupAddIndexerScenario, buildAddIndexerPayload} from '../addIndexer/addIndexerScenarioHelpers.js';
import {buildTransferPayload, DEFAULT_INITIAL_BALANCE} from '../transfer/transferScenarioHelpers.js';

test('penalty attribution: separate Autobase batches self-penalize the malformed writer B', async t => {
    const context = await setupAddIndexerScenario(t, {nodes: 4});
    const admin = context.adminBootstrap;
    const writerA = context.addIndexerScenario.writerPeer;
    const writerB = context.peers[2];

    const addIndexerPayload = await buildAddIndexerPayload(context, {writerPeer: writerA, adminPeer: admin});
    await admin.base.append(addIndexerPayload);
    await admin.base.update();
    await eventFlush();

    await initializeBalances(context, [[writerB.wallet.address, DEFAULT_INITIAL_BALANCE]]);
    await whitelistAddress(context, writerB.wallet.address);
    await promotePeerToWriter(t, context, {readerPeer: writerB, expectedWriterIndex: 2});
    await context.sync();

    const transfer = await buildTransferPayload(context, {
        senderPeer: admin,
        validatorPeer: writerA,
        recipientPeer: writerB
    });

    await Promise.all([
        writerA.base.append(transfer),
        writerB.base.append(Buffer.from('malformed-node-from-b'))
    ]);
    await Promise.all([writerA.base.update(), writerB.base.update()]);
    await context.sync();

    const entryA = await admin.base.view.get(writerA.wallet.address);
    const entryB = await admin.base.view.get(writerB.wallet.address);
    const decodedA = nodeEntryUtils.decode(entryA?.value);
    const decodedB = nodeEntryUtils.decode(entryB?.value);
    t.ok(decodedA && decodedB, 'both writer entries decode');
    if (!decodedA || !decodedB) return;

    t.comment('A isWriter=' + decodedA.isWriter + ' staked=' + b4a.toString(decodedA.stakedBalance, 'hex'));
    t.comment('B isWriter=' + decodedB.isWriter + ' staked=' + b4a.toString(decodedB.stakedBalance, 'hex'));

    t.is(decodedA.isWriter, true, 'indexer A keeps the writer role');
    t.is(decodedB.isWriter, false, 'malformed writer B is downgraded');
    t.ok(b4a.equals(decodedB.stakedBalance, b4a.alloc(16)), 'writer B staked balance is zero');
});
