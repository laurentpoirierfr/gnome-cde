import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GnomeDesktop from 'gi://GnomeDesktop';
import Gio from 'gi://Gio';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {Extension, gettext as _} from 'resource:///org/gnome/shell/extensions/extension.js';
import {AppMenu} from 'resource:///org/gnome/shell/ui/appMenu.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';
import * as DND from 'resource:///org/gnome/shell/ui/dnd.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';

import {appIcon, appsByDrawer, appsMenu} from './drawers.js';

const ICON_SIZE = 36;
const LAUNCHER_WIDTH = 49; // icône, marge intérieure et espacement de panel.css
const SPARE_WIDTH = 110; // bords du panneau et tiroir supplémentaire éventuel
const WORKSPACE_COLORS = 4;
const MAX_NAME = 20; // caractères du nom d'un espace

/** Le panneau frontal : une barre centrée, collée au bas de l'écran principal. */
class FrontPanel {
    constructor() {
        this._signals = [];
        this._appSystem = Shell.AppSystem.get_default();
        this._favorites = AppFavorites.getAppFavorites();
        this._tracker = Shell.WindowTracker.get_default();
        this._workspaces = global.workspace_manager;
        this._rebuildId = 0;
        this._windowSettings = new Gio.Settings({schema_id: 'org.gnome.desktop.wm.preferences'});

        this.actor = new St.BoxLayout({name: 'cdePanel', reactive: true});
        this.actor.connect('destroy', () => this._release());
        this._menus = new PopupMenu.PopupMenuManager(this.actor);
        this._tooltip = new St.Label({style_class: 'dash-label cde-tooltip', visible: false});
        Main.uiGroup.add_child(this._tooltip);

        this._launchers = new St.BoxLayout({style_class: 'cde-group'});
        this._launchers._delegate = {
            handleDragOver: (source, _actor, x) => this._dragOver(source, x),
            acceptDrop: source => this._drop(source),
        };
        this._drawers = new St.BoxLayout({style_class: 'cde-group'});
        this._clock = this._buildClock();
        this._center = this._buildCenter();
        for (const part of [this._clock, this._launchers, this._center, this._drawers])
            this.actor.add_child(part);

        Main.layoutManager.addChrome(this.actor, {affectsStruts: true, trackFullscreen: true});

        this._connect(this.actor, 'notify::size', () => this._place());
        this._connect(Main.layoutManager, 'monitors-changed', () => {
            this._place();
            this._queueRebuild();
        });
        // La vue d'ensemble a son propre dock : on lui laisse la place.
        this._connect(Main.overview, 'showing', () => this._slide(true));
        this._connect(Main.overview, 'hiding', () => this._slide(false));
        this._connect(this._workspaces, 'notify::n-workspaces', () => {
            this._syncWorkspaces();
            this._queueRebuild();
        });
        this._connect(this._workspaces, 'active-workspace-changed', () => this._syncActive());
        // En différé : le changement vient souvent du menu d'un bouton à remplacer.
        this._connect(this._windowSettings, 'changed::workspace-names', () => {
            this._renamed = true;
            this._queueRebuild();
        });
        this._connect(this._appSystem, 'installed-changed', () => this._queueRebuild());
        this._connect(this._appSystem, 'app-state-changed', () => this._queueRebuild());
        this._connect(this._favorites, 'changed', () => this._queueRebuild());
        this._connect(this._tracker, 'notify::focus-app', () => this._syncFocus());

        this._syncWorkspaces();
        this._rebuild();
        this._place();
        if (Main.overview.visible)
            this._slide(true);
    }

    destroy() {
        Main.layoutManager.removeChrome(this.actor);
        this.actor.destroy();
        this._tooltip.destroy(); // après les boutons, qui la masquent en partant
    }

    // Lié à l'acteur : à l'arrêt du Shell, il disparaît sans passer par destroy().
    _release() {
        if (this._rebuildId)
            GLib.source_remove(this._rebuildId);
        this._rebuildId = 0;
        for (const [object, id] of this._signals)
            object.disconnect(id);
        this._signals = [];
    }

    _connect(object, signal, callback) {
        this._signals.push([object, object.connect(signal, callback)]);
    }

    _place() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor)
            return;
        this.actor.set_position(
            monitor.x + Math.round((monitor.width - this.actor.width) / 2),
            monitor.y + monitor.height - this.actor.height);
    }

    _slide(away) {
        this.actor.reactive = !away;
        this.actor.ease({
            translation_y: away ? this.actor.height : 0,
            opacity: away ? 0 : 255,
            duration: 200,
            mode: Clutter.AnimationMode.EASE_OUT_QUAD,
        });
    }

    /** Bouton du panneau, avec étiquette au survol. */
    _button(name, child, styleClass, onClick) {
        const button = new St.Button({
            child,
            style_class: `cde-button ${styleClass}`,
            button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO | St.ButtonMask.THREE,
            accessible_name: name,
            can_focus: true,
            track_hover: true,
            y_align: Clutter.ActorAlign.CENTER,
        });
        button.connect('clicked', (_button, mouse) => {
            this._tooltip.hide();
            onClick(mouse, button);
        });
        button.connect('notify::hover', () => this._syncTooltip(button, name));
        button.connect('destroy', () => this._tooltip.hide());
        return button;
    }

    _syncTooltip(button, name) {
        this._tooltip.visible = button.hover;
        if (!button.hover)
            return;
        this._tooltip.text = name;
        const [x] = button.get_transformed_position();
        const [width] = button.get_transformed_size();
        const [, labelWidth] = this._tooltip.get_preferred_width(-1);
        const [, labelHeight] = this._tooltip.get_preferred_height(-1);
        this._tooltip.set_position(
            Math.max(0, Math.round(x + (width - labelWidth) / 2)),
            Math.round(this.actor.get_transformed_position()[1] - labelHeight - 8));
    }

    _buildClock() {
        const time = new St.Label({style_class: 'cde-time', x_align: Clutter.ActorAlign.CENTER});
        const date = new St.Label({style_class: 'cde-date', x_align: Clutter.ActorAlign.CENTER});
        const box = new St.BoxLayout({
            orientation: Clutter.Orientation.VERTICAL,
            y_align: Clutter.ActorAlign.CENTER,
        });
        box.add_child(time);
        box.add_child(date);

        // WallClock prévient à chaque minute et au changement de fuseau.
        this._wallClock = new GnomeDesktop.WallClock();
        this._settings = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        const update = () => {
            const now = GLib.DateTime.new_now_local();
            const short = this._settings.get_string('clock-format') === '12h' ? '%-I:%M' : '%H:%M';
            time.text = now.format(short);
            date.text = now.format(_('%a %b %-d'));
        };
        this._connect(this._wallClock, 'notify::clock', update);
        this._connect(this._settings, 'changed::clock-format', update);
        update();
        return this._button(_('Calendar'), box, 'cde-clock',
            () => Main.panel.statusArea.dateMenu.menu.toggle());
    }

    _buildCenter() {
        const actions = SystemActions.getDefault();
        const action = (name, icon, run) => this._button(name,
            new St.Icon({icon_name: icon, icon_size: 16}), 'cde-action', run);

        this._grid = new St.Widget({
            style_class: 'cde-workspaces',
            layout_manager: new Clutter.GridLayout({column_spacing: 4, row_spacing: 4}),
            y_align: Clutter.ActorAlign.CENTER,
        });
        const center = new St.BoxLayout({style_class: 'cde-center'});
        center.add_child(action(_('Lock'), 'system-lock-screen-symbolic',
            () => actions.activateLockScreen()));
        center.add_child(this._grid);
        center.add_child(action(_('Log Out'), 'system-log-out-symbolic',
            () => actions.activateLogout()));
        return center;
    }

    _syncWorkspaces() {
        this._grid.destroy_all_children();
        const count = this._workspaces.n_workspaces;
        const columns = Math.max(2, Math.ceil(count / 2));
        for (let i = 0; i < count; i++) {
            const name = this._workspaceName(i);
            const title = _('Workspace %d').replace('%d', i + 1);
            const button = this._button(name ? `${title} – ${name}` : title,
                new St.Label({text: name || `${i + 1}`, x_align: Clutter.ActorAlign.CENTER}),
                `cde-workspace cde-workspace-${i % WORKSPACE_COLORS + 1}`,
                (mouse, source) => {
                    if (mouse === Clutter.BUTTON_SECONDARY)
                        this._openRename(source, i);
                    else
                        this._workspaces.get_workspace_by_index(i)?.activate(global.get_current_time());
                });
            this._grid.layout_manager.attach(button, i % columns, Math.floor(i / columns), 1, 1);
        }
        this._syncActive();
    }

    /** Nom donné à un espace, dans le réglage standard de GNOME ; vide s'il n'en a pas. */
    _workspaceName(index) {
        return this._windowSettings.get_strv('workspace-names')[index]?.trim() ?? '';
    }

    _renameWorkspace(index, name) {
        const names = this._windowSettings.get_strv('workspace-names');
        while (names.length <= index)
            names.push('');
        names[index] = name.trim();
        while (names.length && !names.at(-1))
            names.pop();
        this._windowSettings.set_strv('workspace-names', names);
    }

    /** Champ de saisie au-dessus du bouton : Entrée valide, Échap annule. */
    _openRename(button, index) {
        if (!button._menu) {
            button._menu = this._attachMenu(button, new PopupMenu.PopupMenu(button, 0.5, St.Side.BOTTOM));
            // L'état enfoncé désigne ici l'espace actif, et non le menu ouvert.
            button._menu.connect('open-state-changed', () => this._syncActive());
            const entry = new St.Entry({
                style_class: 'cde-rename',
                hint_text: _('Workspace Name'),
                can_focus: true,
                x_expand: true,
            });
            entry.clutter_text.max_length = MAX_NAME;
            entry.clutter_text.connect('activate', () => {
                button._menu.close();
                this._renameWorkspace(index, entry.text);
            });
            const item = new PopupMenu.PopupBaseMenuItem({reactive: false, can_focus: false});
            item.add_child(entry);
            button._menu.addMenuItem(item);
            button._menu._entry = entry;
        }
        const {_entry: entry} = button._menu;
        entry.text = this._workspaceName(index);
        button._menu.open();
        entry.grab_key_focus();
        entry.clutter_text.set_selection(0, -1);
    }

    _syncActive() {
        const active = this._workspaces.get_active_workspace_index();
        this._grid.get_children().forEach((button, i) => (button.checked = i === active));
    }

    // Plusieurs signaux arrivent souvent ensemble : une seule reconstruction.
    _queueRebuild() {
        if (this._rebuildId || this._dragged) // un glissement finit par une reconstruction
            return;
        this._rebuildId = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this._rebuildId = 0;
            if (!this._dragged)
                this._rebuild();
            return GLib.SOURCE_REMOVE;
        });
    }

    /** Nombre de lanceurs qui tiennent à côté des autres parties du panneau. */
    _launcherLimit() {
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const taken = [this._clock, this._center, this._drawers]
            .reduce((sum, part) => sum + part.get_preferred_width(-1)[1], SPARE_WIDTH * scale);
        const width = Main.layoutManager.primaryMonitor?.width ?? 0;
        return Math.max(1, Math.floor((width - taken) / (LAUNCHER_WIDTH * scale)));
    }

    _rebuild() {
        if (this._renamed) {
            this._renamed = false;
            this._syncWorkspaces();
        }
        this._buildDrawers();

        const running = this._appSystem.get_running();
        const favorites = this._favorites.getFavorites();
        const shown = [...favorites];
        shown.push(...running.filter(app => !shown.includes(app)));
        // Trop large : on retire d'abord les favoris fermés, puis les dernières ouvertes.
        const limit = this._launcherLimit();
        while (shown.length > limit) {
            const closed = shown.findLastIndex(app => !running.includes(app));
            shown.splice(closed, 1); // -1 retire le dernier
        }
        this._launchers.destroy_all_children();
        for (const app of shown)
            this._launchers.add_child(this._buildLauncher(app));

        const extra = [...new Set([...favorites, ...running])].filter(app => !shown.includes(app));
        if (extra.length) {
            this._drawers.insert_child_at_index(
                this._buildDrawer(_('Other favorites and running applications'), 'starred-symbolic', extra), 0);
        }
        this._syncFocus();
    }

    _buildDrawers() {
        this._drawers.destroy_all_children();
        for (const {name, icon, apps} of appsByDrawer(this._appSystem))
            this._drawers.add_child(this._buildDrawer(_(name), icon, apps));
    }

    _buildLauncher(app) {
        const box = new St.Widget({layout_manager: new Clutter.BinLayout()});
        box.add_child(appIcon(app, ICON_SIZE));
        box.add_child(new St.Widget({
            style_class: 'cde-running',
            visible: app.state !== Shell.AppState.STOPPED,
            x_align: Clutter.ActorAlign.CENTER,
            y_align: Clutter.ActorAlign.END,
            x_expand: true,
            y_expand: true,
        }));
        const button = this._button(app.get_name(), box, 'cde-launcher', (mouse, source) => {
            if (mouse === Clutter.BUTTON_SECONDARY)
                this._openAppMenu(source, app);
            else if (mouse === Clutter.BUTTON_MIDDLE && app.can_open_new_window())
                app.open_new_window(-1);
            else
                this._activate(app);
        });
        button._app = app;
        if (!app.is_window_backed()) // sans fiche installée, rien à épingler
            this._makeDraggable(button);
        return button;
    }

    _makeDraggable(button) {
        button._delegate = {
            button,
            getDragActor: () => appIcon(button._app, ICON_SIZE),
            getDragActorSource: () => button,
        };
        const draggable = DND.makeDraggable(button, {timeoutThreshold: 200});
        let origin = 0;
        draggable.connect('drag-begin', () => {
            this._dragged = button;
            this._tooltip.hide();
            origin = this._launchers.get_children().indexOf(button);
            button.opacity = 90;
        });
        draggable.connect('drag-cancelled', () => this._launchers.set_child_at_index(button, origin));
        draggable.connect('drag-end', () => {
            this._dragged = null;
            button.opacity = 255;
            this._queueRebuild();
        });
    }

    /** Lanceurs épinglés, dans l'ordre affiché, sans celui qu'on déplace. */
    _pinnedExcept(button) {
        return this._launchers.get_children()
            .filter(b => b !== button && this._favorites.isFavorite(b._app.get_id()));
    }

    /** Fait suivre au lanceur la position du pointeur, parmi les applications épinglées. */
    _dragOver(source, x) {
        const button = source?.button;
        if (!button || button !== this._dragged)
            return DND.DragMotionResult.CONTINUE;
        const rtl = this._launchers.text_direction === Clutter.TextDirection.RTL;
        const index = this._pinnedExcept(button).filter(b => {
            const middle = b.allocation.x1 + b.allocation.get_width() / 2;
            return rtl ? middle > x : middle < x;
        }).length;
        if (this._launchers.get_child_at_index(index) !== button)
            this._launchers.set_child_at_index(button, index);
        return DND.DragMotionResult.MOVE_DROP;
    }

    /** Enregistre la nouvelle place ; une application seulement ouverte est épinglée. */
    _drop(source) {
        const button = source?.button;
        if (!button || button !== this._dragged)
            return false;
        const id = button._app.get_id();
        const pinned = this._pinnedExcept(button);
        const index = this._launchers.get_children().indexOf(button);
        // Des favoris peuvent manquer à l'écran, faute de place : se repérer aux voisins.
        const order = this._favorites.getFavorites().map(app => app.get_id()).filter(other => other !== id);
        const position = index < pinned.length
            ? order.indexOf(pinned[index]._app.get_id())
            : order.indexOf(pinned.at(-1)?._app.get_id()) + 1;
        if (!this._favorites.isFavorite(id))
            this._favorites.addFavoriteAtPos(id, position);
        else if (this._favorites.getFavorites()[position]?.get_id() !== id)
            this._favorites.moveFavoriteToPos(id, position);
        return true;
    }

    /** Ouvre l'application ou, si elle a déjà le focus, passe à sa fenêtre suivante. */
    _activate(app) {
        const windows = app.get_windows().filter(w => !w.skip_taskbar);
        if (windows.length > 1 && this._tracker.focus_app === app)
            Main.activateWindow(windows.at(-1));
        else
            app.activate();
    }

    _attachMenu(button, menu) {
        menu.actor.hide();
        Main.uiGroup.add_child(menu.actor);
        this._menus.addMenu(menu);
        menu.connect('open-state-changed', (_menu, open) => (button.checked = open));
        button.connect('destroy', () => menu.destroy());
        return menu;
    }

    _openAppMenu(button, app) {
        if (!button._menu) {
            button._menu = this._attachMenu(button, new AppMenu(button, St.Side.BOTTOM, {
                favoritesSection: true,
                showSingleWindows: true,
            }));
            button._menu.setApp(app);
        }
        button._menu.open();
    }

    _buildDrawer(name, icon, apps) {
        const box = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL});
        box.add_child(new St.Icon({
            icon_name: 'pan-up-symbolic',
            style_class: 'cde-drawer-arrow',
            icon_size: 12,
            x_align: Clutter.ActorAlign.CENTER,
        }));
        box.add_child(new St.Icon({icon_name: icon, icon_size: 22, x_align: Clutter.ActorAlign.CENTER}));

        const button = this._button(name, box, 'cde-drawer', (_mouse, source) => {
            source._menu ??= this._attachMenu(source, appsMenu(source, 0.5, St.Side.BOTTOM, name, apps));
            source._menu.toggle();
        });
        return button;
    }

    _syncFocus() {
        for (const button of this._launchers.get_children()) {
            if (button._app === this._tracker.focus_app)
                button.add_style_class_name('cde-focused');
            else
                button.remove_style_class_name('cde-focused');
        }
    }
}

export default class GnomeCdePanel extends Extension {
    enable() {
        this._panel = new FrontPanel();
    }

    disable() {
        this._panel?.destroy();
        this._panel = null;
    }
}
