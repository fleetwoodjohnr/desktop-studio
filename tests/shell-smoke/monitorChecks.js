import Gio from 'gi://Gio';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {assert, readConfig, sleep, waitFor, writeConfig} from './topBarChecks.js';

async function configure(...args) {
    const process = Gio.Subprocess.new(['gdctl', 'set', ...args], Gio.SubprocessFlags.NONE);
    await process.wait_check_async(null);
    await sleep(300);
}

export async function runMonitorChecks(forge) {
    const manager = global.backend.get_monitor_manager();
    const connectors = manager.get_monitors().map(m => m.get_connector());
    const index = connector => manager.get_monitor_for_connector(connector);
    const primary = connectors.find(c => index(c) === Main.layoutManager.primaryIndex);
    const external = connectors.find(c => c !== primary);
    const screen = connector => Main.layoutManager.monitors[index(connector)];
    assert(connectors.length === 2 && index(external) > 0, 'Expected two virtual outputs');
    const cfg = readConfig();
    const [laptop, docked] = cfg.widgets;
    for (const entry of [laptop, docked])
        Object.assign(entry, {x: 80, y: 120, width: 250, height: 200});
    cfg.widgets = [laptop, docked];
    docked.monitor = index(external); // Legacy widget and named layout.
    cfg.layouts = {Docked: [{...docked}]};
    writeConfig(cfg);
    assert(await waitFor(() => readConfig().layouts?.Docked?.[0].monitor === external &&
        forge._widgets.length === 2), 'Saved monitor indices did not migrate to connectors');
    const saved = JSON.stringify(readConfig());
    const actor = id => forge._widgets.find(r => r.entry.id === id)?.widget;
    const at = (id, monitor) => actor(id)?.x === monitor.x + 80 && actor(id).y === monitor.y + 120;
    const arranged = () => at(laptop.id, Main.layoutManager.primaryMonitor) && at(docked.id, screen(external));
    assert(await waitFor(arranged), 'Widgets did not reach their selected outputs');
    await configure('-L', '-M', external, '--primary', '--x', '0', '-L', '-M', primary, '--right-of', external);
    assert(await waitFor(() => Main.layoutManager.primaryIndex === index(external) && arranged()),
        'Primary widget did not follow the new primary display');
    await configure('-L', '-M', external, '-L', '-M', primary, '--primary', '--right-of', external);
    assert(await waitFor(() => screen(primary).x > 0 && arranged()), 'Rearranged output lost its layout');
    await configure('-L', '-M', primary, '--primary');
    const a = actor(laptop.id), b = actor(docked.id);
    assert(await waitFor(() => Main.layoutManager.monitors.length === 1 && at(laptop.id, screen(primary)) &&
        (b.x + b.width <= a.x || b.x >= a.x + a.width || b.y + b.height <= a.y || b.y >= a.y + a.height)),
    'Unplugged display widgets overlapped a stationary widget');
    assert(b.x >= 0 && b.y >= 0 && b.x + b.width <= screen(primary).width &&
        b.y + b.height <= screen(primary).height, 'Fallback extends beyond the visible display');
    await sleep(500);
    assert(saved === JSON.stringify(readConfig()), 'Unplugging rewrote the saved layout');
    // Simulate reloading the extension while an output is absent.
    forge._stopSession();
    forge._startSession();
    await configure('-L', '-M', primary, '--primary', '-L', '-M', external, '--right-of', primary);
    assert(await waitFor(arranged), 'Reconnected output did not recover its original layout');
    assert(saved === JSON.stringify(readConfig()), 'Reconnection rewrote the saved layout');
}
