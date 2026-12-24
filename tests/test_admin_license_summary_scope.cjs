const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

test('global Total is independent of a filter and visibly unavailable on failure', async () => {
    const html = fs.readFileSync(path.join(__dirname, '../admin/licenses.html'), 'utf8');
    const get = name => html.match(new RegExp('^        async function ' + name + '\\([\\s\\S]+?^        }', 'm'))[0];
    const nodes = { 'filter-status': { value: '' } };
    const calls = [];
    let globalUnavailable = false;
    const context = {
        currentPage: 1,
        document: { getElementById: id => nodes[id] ??= {} },
        api: { listLicenses: async params => {
            calls.push(params);
            if (!params.status && globalUnavailable) throw new Error('synthetic failure');
            const counts = { active: 0, expired: 4, revoked: 8 };
            return { data: { items: [], total: counts[params.status] ?? 42 } };
        }},
    };
    const { loadLicenses, loadStats } = vm.runInNewContext(
        [get('loadLicenses'), get('loadStats'), '({loadLicenses, loadStats})'].join('\n'),
        context,
    );
    await loadStats();
    assert.equal(nodes['stat-total'].textContent, 42);
    assert.equal(nodes['stat-active'].textContent, 0);
    nodes['filter-status'].value = 'expired';
    await loadLicenses();
    assert.equal(calls.at(-1).status, 'expired');
    assert.equal(nodes['stat-total'].textContent, 42);
    globalUnavailable = true;
    await loadStats();
    assert.equal(nodes['stat-total'].textContent, '?');
    assert.equal(nodes['stat-active'].textContent, 0);
});
