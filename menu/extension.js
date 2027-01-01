import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {Extension, InjectionManager, gettext as _} from 'resource:///org/gnome/shell/extensions/extension.js';
import {BackgroundMenu} from 'resource:///org/gnome/shell/ui/backgroundMenu.js';
import * as BoxPointer from 'resource:///org/gnome/shell/ui/boxpointer.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';

import {appsByDrawer, appsMenu} from './drawers.js'; // copié depuis panel/ à la génération

const STYLE_MANAGER = 'org.gnomecde.Style.desktop';

/** Une catégorie : un clic ouvre sa liste sur le côté, comme sous CDE. */
function addCategory(menu, {name, icon, apps}) {
    const item = new PopupMenu.PopupImageMenuItem(_(name), icon);
    item.add_child(new St.Icon({
        icon_name: 'go-next-symbolic',
        style_class: 'popup-menu-arrow',
        x_expand: true,
        x_align: Clutter.ActorAlign.END,
    }));
    menu.addMenuItem(item);

    const list = appsMenu(item, 0, St.Side.LEFT, _(name), apps, () => menu.close());
    list.actor.hide();
    Main.uiGroup.add_child(list.actor);
    // Le gestionnaire passe d'une liste à l'autre au survol des catégories.
    menu._cdeLists.addMenu(list);
    item.activate = () => list.open(BoxPointer.PopupAnimation.FADE);

    // Liste ouverte, elle seule reçoit les événements : rendre la main au
    // menu quand le pointeur y revient, et tout fermer sur un clic ailleurs.
    list.actor.connect('captured-event', (_actor, event) => {
        const target = global.stage.get_event_actor(event);
        const type = event.type();
        if (!target || list.actor.contains(target) || item.contains(target))
            return Clutter.EVENT_PROPAGATE;
        if (menu.actor.contains(target)) {
            if (type === Clutter.EventType.ENTER)
                list.close(BoxPointer.PopupAnimation.FADE);
        } else if (type === Clutter.EventType.BUTTON_PRESS || type === Clutter.EventType.TOUCH_BEGIN) {
            list.close();
            menu.close(BoxPointer.PopupAnimation.FULL);
        }
        return Clutter.EVENT_PROPAGATE;
    });
    item.connect('destroy', () => list.destroy());
}

/** Remplit le menu du fond : applications, réglages, session. */
function fill(menu) {
    const apps = Shell.AppSystem.get_default();
    const actions = SystemActions.getDefault();
    menu.removeAll();
    menu._cdeLists = new PopupMenu.PopupMenuManager(menu.actor);
    menu.actor.add_style_class_name('cde-menu');

    menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem(_('Workspace Menu')));
    for (const drawer of appsByDrawer(apps))
        addCategory(menu, drawer);

    const launch = (label, id, icon) => {
        const app = apps.lookup_app(id);
        if (app)
            menu.addAction(label, () => app.activate(), icon);
    };
    menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    menu.addAction(_('Run a Command…'), () => Main.openRunDialog(), 'utilities-terminal-symbolic');
    launch(_('Style Manager'), STYLE_MANAGER, 'preferences-desktop-wallpaper-symbolic');
    launch(_('Display Settings'), 'gnome-display-panel.desktop', 'video-display-symbolic');
    launch(_('Settings'), 'org.gnome.Settings.desktop', 'preferences-system-symbolic');

    menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    menu.addAction(_('Lock'), () => actions.activateLockScreen(), 'system-lock-screen-symbolic');
    menu.addAction(_('Log Out'), () => actions.activateLogout(), 'system-log-out-symbolic');
}

export default class GnomeCdeMenu extends Extension {
    enable() {
        // Chaque écran a son menu, recréé avec le fond : on agit à l'ouverture
        // plutôt que de suivre ces objets un par un.
        this._injections = new InjectionManager();
        this._injections.overrideMethod(BackgroundMenu.prototype, 'open', original =>
            function (...args) {
                fill(this);
                original.apply(this, args);
            });
    }

    disable() {
        this._injections.clear();
        this._injections = null;
        Main.layoutManager._updateBackgrounds(); // recrée les menus d'origine
    }
}
