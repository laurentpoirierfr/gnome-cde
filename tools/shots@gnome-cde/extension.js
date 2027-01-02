import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';

const wait = ms => new Promise(resolve =>
    GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => (resolve(), GLib.SOURCE_REMOVE)));

async function shoot(name, cursor = false) {
    const file = Gio.File.new_for_path(`${GLib.getenv('CDE_SHOTS')}/${name}.png`);
    const stream = file.replace(null, false, Gio.FileCreateFlags.NONE, null);
    await new Promise((resolve, reject) => {
        new Shell.Screenshot().screenshot(cursor, stream, (shot, result) => {
            try {
                resolve(shot.screenshot_finish(result));
            } catch (e) {
                reject(e);
            }
        });
    });
    stream.close(null);
}

// Lance les deux démos ensemble et place chaque fenêtre dès qu'elle existe.
async function launchDemos() {
    const places = new Map([['Application GTK 3', [90, 60]], ['Gestionnaire de style', [560, 90]]]);
    for (const script of ['demo_gtk3.py', 'demo_gtk4.py']) {
        Gio.Subprocess.new(['python3', `${GLib.getenv('CDE_TOOLS')}/${script}`],
            Gio.SubprocessFlags.NONE);
    }
    const find = title => global.get_window_actors()
        .filter(a => a.visible && a.width > 1)
        .map(a => a.meta_window).find(w => w.title === title);
    for (let i = 0; i < 100 && ![...places.keys()].every(find); i++)
        await wait(100);
    for (const [title, [x, y]] of places) {
        const window = find(title);
        if (!window)
            throw new Error(`fenêtre absente : ${title}`);
        window.move_frame(true, x, y);
    }
    find('Gestionnaire de style').activate(global.get_current_time());
    await wait(1500);
}

// De vraies applications, dont les barres de titre sont plus chargées.
async function shootApps(scene = 'applis') {
    const show = `${GLib.getenv('CDE_TOOLS')}/terminal_sheet.sh`;
    const apps = scene === 'terminal' ? [['ghostty', '-e', show], ['ptyxis', '-s', '--', show]] : [['nautilus', '--new-window'], ['gnome-text-editor', '--new-window'],
        ['gnome-calculator'], ['gnome-control-center', 'mouse']];
    for (const argv of apps)
        Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE);
    const windows = () => global.get_window_actors().map(a => a.meta_window)
        .filter(w => w.window_type === 0 && !w.skip_taskbar);
    for (let i = 0; i < 120 && windows().length < apps.length; i++)
        await wait(100);
    await wait(2000);
    for (const w of windows()) {
        const id = `${w.get_wm_class()}`.toLowerCase();
        const at = ['nautilus', 'texteditor', 'calculator', 'settings', 'ghostty', 'ptyxis'].findIndex(n => id.includes(n));
        console.log(`shots: fenêtre ${id}`);
        w.move_resize_frame(true, ...[[10, 40, 780, 400], [810, 40, 780, 400], [10, 450, 400, 440], [430, 450, 980, 440],
            [10, 40, 780, 500], [810, 40, 780, 500]][Math.max(at, 0)]);
        w.activate(global.get_current_time());
        await wait(300);
    }
    await wait(1000);
    await shoot(scene);
}

// Survol réel : un pointeur virtuel passe sur les boutons de fenêtre.
async function shootHover() {
    const seat = Clutter.get_default_backend().get_default_seat();
    const pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    for (const [name, x, y] of [
        ['survol-gtk4-fermer', 1397, 118], ['survol-gtk4-agrandir', 1369, 118],
        ['survol-gtk3-fermer', 510, 83], ['survol-gtk3-agrandir', 476, 83],
    ]) {
        pointer.notify_absolute_motion(GLib.get_monotonic_time(), x - 2, y);
        await wait(60);
        pointer.notify_absolute_motion(GLib.get_monotonic_time(), x, y);
        await wait(450);
        await shoot(name);
    }
    pointer.notify_absolute_motion(GLib.get_monotonic_time(), 800, 760);
    await wait(200);
}

// Glisser-déposer : réordonner, épingler une application ouverte, puis annuler.
async function shootDrag() {
    const front = Main.extensionManager.lookup('gnome-cde-panel@theme').stateObj._panel;
    const seat = Clutter.get_default_backend().get_default_seat();
    const pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const move = (x, y) => pointer.notify_absolute_motion(GLib.get_monotonic_time(), x, y);
    const press = down => pointer.notify_button(GLib.get_monotonic_time(), Clutter.BUTTON_PRIMARY,
        down ? Clutter.ButtonState.PRESSED : Clutter.ButtonState.RELEASED);
    const ids = () => front._launchers.get_children().map(b => b._app.get_id().replace('.desktop', ''));
    const center = i => {
        const b = front._launchers.get_child_at_index(i);
        const [x, y] = b.get_transformed_position();
        return [x + b.width / 2, y + b.height / 2];
    };
    const drag = async (from, to, name, drop = null) => {
        const before = ids();
        const [x1, y1] = center(from), [x2, y2] = drop ?? center(to).map((v, k) => v + (k ? 0 : Math.sign(to - from) * 6));
        move(x1, y1);
        await wait(150);
        press(true);
        await wait(80);
        for (let i = 1; i <= 12; i++) {
            move(x1 + (x2 - x1) * i / 12, y1 + (y2 - y1) * i / 12);
            await wait(25);
        }
        await wait(300);
        if (name)
            await shoot(name);
        press(false);
        await wait(900);
        console.log(`shots: glisser ${before[from]} (${from} vers ${drop ? 'dehors' : to})`);
        console.log(`shots:   avant ${before.join(' ')}`);
        console.log(`shots:   après ${ids().join(' ')}`);
        console.log(`shots:   favoris ${global.settings.get_strv('favorite-apps').join(' ').replaceAll('.desktop', '')}`);
    };
    Gio.Subprocess.new(['gnome-text-editor', '--new-window'], Gio.SubprocessFlags.NONE);
    await wait(3000);
    console.log(`shots: favoris au départ ${global.settings.get_strv('favorite-apps').join(' ')}`);
    await drag(0, 3, 'glisser');
    await drag(4, 1);
    await drag(2, 2, null, [800, 400]);
    await drag(0, ids().length - 1);
    await drag(ids().findIndex(id => id.includes('TextEditor')), 1, 'epingler');
    await drag(ids().findIndex(id => id.startsWith('window:')), 0);
    const windows = global.get_window_actors().length;
    const [x, y] = center(ids().findIndex(id => id.includes('Calculator')));
    move(x, y);
    await wait(150);
    press(true);
    await wait(60);
    press(false);
    await wait(2500);
    console.log(`shots: clic simple, fenêtres ${windows} puis ${global.get_window_actors().length}, ` +
        `glissement en cours ${!!front._dragged}`);
}

// Espaces nommés : clic droit, saisie au clavier, annulation, effacement.
async function shootNames() {
    const front = Main.extensionManager.lookup('gnome-cde-panel@theme').stateObj._panel;
    const seat = Clutter.get_default_backend().get_default_seat();
    const pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const keyboard = seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    const type = async keys => {
        for (const key of keys) {
            for (const state of [Clutter.KeyState.PRESSED, Clutter.KeyState.RELEASED])
                keyboard.notify_keyval(GLib.get_monotonic_time(), key, state);
            await wait(40);
        }
    };
    const text = string => [...string].map(c => c.charCodeAt(0));
    const click = async (index, button) => {
        const b = front._grid.get_children()[index];
        const [x, y] = b.get_transformed_position();
        pointer.notify_absolute_motion(GLib.get_monotonic_time(), x + b.width / 2, y + b.height / 2);
        await wait(120);
        for (const state of [Clutter.ButtonState.PRESSED, Clutter.ButtonState.RELEASED])
            pointer.notify_button(GLib.get_monotonic_time(), button, state);
        await wait(500);
    };
    const report = what => console.log(`shots: ${what} : ${front._grid.get_children()
        .map(b => `${b.child.text}${b.checked ? '*' : ''}`).join(' | ')} ; réglage ` +
        `${JSON.stringify(new Gio.Settings({schema_id: 'org.gnome.desktop.wm.preferences'}).get_strv('workspace-names'))}` +
        ` ; panneau ${front.actor.width} px, ${front._launchers.get_n_children()} lanceurs`);
    report('départ');
    for (const [i, name] of ['Courrier', 'Web', 'Musique', 'Un nom vraiment trop long'].entries()) {
        await click(i, Clutter.BUTTON_SECONDARY);
        await type(text(name));
        if (i === 2)
            await shoot('renommer');
        await type([Clutter.KEY_Return]);
        await wait(400);
        report(`nommé ${name}`);
    }
    await click(1, Clutter.BUTTON_PRIMARY);
    report('clic gauche sur 2');
    await click(0, Clutter.BUTTON_SECONDARY);
    await type([...text('raté'), Clutter.KEY_Escape]);
    await wait(400);
    report('annulé');
    await shoot('espaces');
    await click(3, Clutter.BUTTON_SECONDARY);
    await type([Clutter.KEY_BackSpace, Clutter.KEY_Return]);
    await wait(400);
    report('4 effacé');
    pointer.notify_absolute_motion(GLib.get_monotonic_time(), 800, 300);
    Main.openRunDialog();
    await wait(700);
    await shoot('commande');
    await type([Clutter.KEY_Escape]);
    await wait(400);
    Main.overview.show();
    await wait(1200);
    await shoot('vue');
    await type(text('cal'));
    await wait(1200);
    await shoot('recherche');
}

async function shootPanel(front) {
    console.log(`shots: panneau ${front.actor.width} px sur ${global.screen_width}, ` +
        `${front._launchers.get_n_children()} lanceurs`);
    console.log(`shots: lanceurs ${front._launchers.get_children().map(b => b._app.get_id()).join(' ')}`);
    console.log(`shots: libellés ${[front._clock, ...front._drawers.get_children(), ...front._grid.get_children()]
        .map(b => b.accessible_name).join(' | ')}`);
    const click = button => button.emit('clicked', 1);
    const drawer = front._drawers.get_children().at(-1);
    click(drawer);
    await wait(600);
    await shoot('tiroir');
    click(drawer);
    await wait(300);

    const launcher = front._launchers.get_children().at(-1);
    launcher.emit('clicked', 3);
    await wait(600);
    await shoot('clic-droit');
    launcher._menu.close();
    await wait(300);

    // Fenêtre maximisée : elle doit s'arrêter au-dessus du panneau.
    const window = global.display.focus_window;
    window.maximize();
    await wait(600);
    const bottom = window.get_frame_rect().y + window.get_frame_rect().height;
    console.log(`shots: maximisée jusqu'à ${bottom}, panneau à ${front.actor.y}`);
    await shoot('maximisee');
    window.unmaximize();

    click(front._grid.get_children()[1]);
    await wait(600);
    console.log(`shots: espace actif ${global.workspace_manager.get_active_workspace_index()}`);
    await shoot('espace-2');
    click(front._grid.get_children()[0]);
    await wait(600);

    // Le panneau doit se retirer et revenir sans erreur ni résidu.
    const manager = Main.extensionManager;
    const before = Main.uiGroup.get_n_children();
    manager.disableExtension('gnome-cde-panel@theme');
    await wait(400);
    manager.enableExtension('gnome-cde-panel@theme');
    await wait(600);
    console.log(`shots: uiGroup ${before} -> ${Main.uiGroup.get_n_children()}`);
}

// Activation au survol, et pointeurs selon l'endroit visé.
async function shootMouse() {
    const seat = Clutter.get_default_backend().get_default_seat();
    const pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const go = async (x, y) => {
        for (const step of [-3, -1, 0]) {
            pointer.notify_absolute_motion(GLib.get_monotonic_time(), x + step, y);
            await wait(60);
        }
        await wait(900); // au-delà du délai de passage au premier plan
    };
    const report = where => {
        const focus = global.display.focus_window;
        const top = global.get_window_actors().map(a => a.meta_window)
            .filter(w => w.get_wm_class()?.includes('emo') || w.title?.includes('GTK 3') || w.title?.includes('style')).at(-1);
        console.log(`shots: pointeur sur ${where}, actif « ${focus?.title} », devant « ${top?.title} »`);
    };
    for (const [name, x, y] of [
        ['gtk4', 1000, 560], ['gtk3-texte', 250, 225], ['gtk3', 300, 560], ['bureau', 1480, 300],
        ['gtk4-bord', 1418, 500], ['gtk4-coin', 1418, 808],
    ]) {
        await go(x, y);
        report(name);
        await shoot(`souris-${name}`, true);
    }
}

// Menu du fond, par de vrais clics droits.
async function shootMenu() {
    await wait(1500);
    const seat = Clutter.get_default_backend().get_default_seat();
    const pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
    const click = async (x, y, button) => {
        for (const px of [x - 1, x]) {
            pointer.notify_absolute_motion(GLib.get_monotonic_time(), px, y);
            await wait(60);
        }
        pointer.notify_button(GLib.get_monotonic_time(), button, Clutter.ButtonState.PRESSED);
        await wait(60);
        pointer.notify_button(GLib.get_monotonic_time(), button, Clutter.ButtonState.RELEASED);
        await wait(700);
    };
    const menu = () => Main.layoutManager._bgManagers[0].backgroundActor._backgroundMenu;
    const items = () => menu()._getMenuItems();
    const labels = () => items().map(i => i.label?.text ?? '').filter(Boolean).join(' | ');
    const lists = () => menu()._cdeLists;
    const at = actor => {
        const [x, y] = actor.get_transformed_position();
        return [Math.round(x) + 60, Math.round(y) + 15];
    };
    const hover = async (x, y) => {
        for (const px of [x - 2, x]) {
            pointer.notify_absolute_motion(GLib.get_monotonic_time(), px, y);
            await wait(60);
        }
        await wait(500);
    };
    const report = what => {
        const list = lists()?.activeMenu;
        const box = list?.actor.get_transformed_extents();
        console.log(`shots: ${what} : menu ${menu().isOpen}, liste ${list?.sourceActor.label.text ?? 'aucune'}` +
            (box ? ` de ${Math.round(box.get_y())} à ${Math.round(box.get_y() + box.get_height())}` : ''));
    };

    // Le menu doit suivre le pointeur à chaque ouverture.
    for (const [x, y] of [[300, 120], [900, 260]]) {
        const proto = Object.getPrototypeOf(menu());
        const open = proto.open;
        proto.open = function (...args) {
            const start = GLib.get_monotonic_time();
            open.apply(this, args);
            console.log(`shots: ouverture en ${Math.round((GLib.get_monotonic_time() - start) / 1000)} ms`);
        };
        await click(x, y, Clutter.BUTTON_SECONDARY);
        proto.open = open;
        console.log(`shots: clic en ${x},${y}, menu en ${menu().actor.get_transformed_position()}`);
        await click(1400, 600, Clutter.BUTTON_PRIMARY);
        console.log(`shots: clic ailleurs, menu ${menu().isOpen}`);
    }
    await click(600, 200, Clutter.BUTTON_SECONDARY);
    console.log(`shots: menu ouvert ${menu().isOpen} : ${labels()}`);
    await shoot('menu');
    await click(...at(items()[1]), Clutter.BUTTON_PRIMARY);
    report('clic sur la première catégorie');
    await hover(...at(items()[7]));
    report('survol de la dernière');
    await shoot('menu-categorie');
    await hover(...at(items()[9]));
    report('retour sur une action');
    await click(...at(items()[7]), Clutter.BUTTON_PRIMARY);
    await click(1400, 300, Clutter.BUTTON_PRIMARY);
    report('clic ailleurs');
    await click(1560, 780, Clutter.BUTTON_SECONDARY);
    await click(...at(items()[7]), Clutter.BUTTON_PRIMARY);
    report('près du coin');
    await shoot('menu-bord');
    const choice = lists().activeMenu.box.get_children().at(-1).child.get_children()
        .find(i => i.get_children().some(c => c.text?.startsWith('Calc')));
    await click(...at(choice), Clutter.BUTTON_PRIMARY);
    await wait(2500);
    report('application choisie');
    console.log(`shots: fenêtres ${global.get_window_actors().map(a => a.meta_window.title)}, modale ${Main.modalCount}`);

    Main.extensionManager.disableExtension('gnome-cde-menu@theme');
    await wait(500);
    await click(20, 850, Clutter.BUTTON_SECONDARY);
    console.log(`shots: sans l'extension : ${labels()}`);
}

// Le gestionnaire change la palette d'un Shell en marche (voir demo_style.py).
async function shootStyle() {
    Gio.Subprocess.new(['python3', `${GLib.getenv('CDE_TOOLS')}/demo_style.py`],
        Gio.SubprocessFlags.NONE);
    await wait(3500);
    if (!global.get_window_actors().some(a => a.meta_window.title?.includes('tyle'))) {
        console.log('shots: ÉCHEC, le gestionnaire de style ne s\'est pas ouvert');
        return;
    }
    await shoot('style-avant');
    await wait(2000);
    await shoot('style-apercu');
    // Attendre la fin réelle de l'installation, et la mesurer.
    const state = Gio.File.new_for_path(`${GLib.get_user_data_dir()}/gnome-cde/state.json`);
    const start = GLib.get_monotonic_time();
    const applied = () => new TextDecoder().decode(state.load_contents(null)[1]).includes('Delphinium');
    for (let i = 0; i < 200 && !applied(); i++)
        await wait(100);
    console.log(`shots: palette appliquée ${applied()}, ${Math.round((GLib.get_monotonic_time() - start) / 1000)} ms`);
    await wait(2000);
    const mouse = new Gio.Settings({schema_id: 'org.gnome.desktop.wm.preferences'});
    console.log(`shots: fond ${JSON.parse(new TextDecoder().decode(state.load_contents(null)[1])).backdrop}`);
    console.log(`shots: délai ${mouse.get_int('auto-raise-delay')} ms, survol ${mouse.get_string('focus-mode')}`);
    await shoot('style-applique');
}

async function run() {
    await wait(1000);
    Main.overview.hide();
    if (GLib.getenv('CDE_SCENE') === 'style')
        return shootStyle();
    if (GLib.getenv('CDE_SCENE') === 'menu')
        return shootMenu();
    if (GLib.getenv('CDE_SCENE') === 'applis')
        return shootApps();
    if (GLib.getenv('CDE_SCENE') === 'terminal')
        return shootApps('terminal');
    await launchDemos();
    if (GLib.getenv('CDE_SCENE') === 'glisser')
        return shootDrag();
    if (GLib.getenv('CDE_SCENE') === 'espaces')
        return shootNames();
    if (GLib.getenv('CDE_SCENE') === 'souris')
        return shootMouse();
    await shoot('bureau');
    await shootHover();

    Main.panel.statusArea.quickSettings.menu.open(false);
    await wait(600);
    await shoot('reglages');
    Main.panel.statusArea.quickSettings.menu.close(false);

    const source = MessageTray.getSystemSource();
    source.addNotification(new MessageTray.Notification({
        source, title: 'Sauvegarde terminée', body: '128 fichiers copiés.',
    }));
    await wait(700);
    Main.panel.statusArea.dateMenu.menu.open(false);
    await wait(700);
    await shoot('calendrier');
    Main.panel.statusArea.dateMenu.menu.close(false);

    const front = Main.extensionManager.lookup('gnome-cde-panel@theme')?.stateObj?._panel;
    if (front)
        await shootPanel(front);

    Main.overview.show();
    await wait(1500);
    await shoot('apercu');
}

export default class Shots extends Extension {
    enable() {
        run().catch(e => logError(e, 'shots')).finally(() => global.context.terminate());
    }

    disable() {}
}
