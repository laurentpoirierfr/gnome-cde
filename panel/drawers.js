import Clutter from 'gi://Clutter';
import St from 'gi://St';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {OURS} from './icons.js'; // noms d'icônes du thème, écrits à la génération

// Catégories du panneau et du menu, dans l'ordre d'affichage ; leur nom est
// traduit à l'emploi. Une application va dans la première qui reconnaît l'une
// de ses catégories freedesktop ; la dernière recueille les autres.
export const DRAWERS = [
    {id: 'dev', name: 'Development', icon: 'applications-engineering-symbolic', match: ['Development']},
    {id: 'office', name: 'Office', icon: 'x-office-document-symbolic', match: ['Office']},
    {id: 'internet', name: 'Internet', icon: 'web-browser-symbolic', match: ['Network']},
    {id: 'graphics', name: 'Graphics', icon: 'applications-graphics-symbolic', match: ['Graphics']},
    {id: 'media', name: 'Sound & Video', icon: 'applications-multimedia-symbolic', match: ['AudioVideo', 'Audio', 'Video']},
    {id: 'games', name: 'Games', icon: 'applications-games-symbolic', match: ['Game']},
    {id: 'system', name: 'System', icon: 'applications-system-symbolic', match: ['System', 'Settings']},
    {id: 'other', name: 'Utilities', icon: 'applications-utilities-symbolic', match: []},
];

/**
 * @param {string|null} categories - champ Categories d'un fichier .desktop
 * @returns {string} identifiant du tiroir
 */
export function drawerFor(categories) {
    const own = (categories ?? '').split(';');
    return (DRAWERS.find(({match}) => match.some(c => own.includes(c))) ?? DRAWERS.at(-1)).id;
}

/**
 * @param {Shell.AppSystem} appSystem - registre des applications
 * @returns {object[]} tiroirs non vides, avec leurs applications triées dans `apps`
 */
export function appsByDrawer(appSystem) {
    const contents = new Map(DRAWERS.map(({id}) => [id, []]));
    for (const info of appSystem.get_installed()) {
        const app = info.should_show() && appSystem.lookup_app(info.get_id());
        if (app)
            contents.get(drawerFor(info.get_categories())).push(app);
    }
    return DRAWERS
        .map(drawer => ({
            ...drawer,
            apps: contents.get(drawer.id).sort((a, b) => a.get_name().localeCompare(b.get_name())),
        }))
        .filter(({apps}) => apps.length);
}

// Applications qui désignent leur icône par un fichier, hors de portée du
// thème : leur donner l'icône de même rôle. Les logos de marque restent tels quels.
const THEMED = {'snap-store_snap-store.desktop': 'org.gnome.Software'};

/**
 * @param {Shell.App} app - application
 * @param {number} size - côté, en pixels
 * @returns {Clutter.Actor} son icône, celle du thème si possible
 */
export function appIcon(app, size) {
    const name = THEMED[app.get_id()];
    if (name)
        return new St.Icon({icon_name: name, fallback_gicon: app.get_icon(), icon_size: size});
    if (app.get_icon()?.get_names?.().some(n => OURS.has(n)))
        return app.create_icon_texture(size);

    // Hors du thème : le logo, teinté, sur un socle aux couleurs de la palette.
    const tile = new St.Bin({
        style_class: size < 32 ? 'cde-tile cde-tile-small' : 'cde-tile',
        width: size - 2,
        height: size - 2,
        x_align: Clutter.ActorAlign.CENTER,
        y_align: Clutter.ActorAlign.CENTER,
    });
    const logo = app.create_icon_texture(Math.round(size * 0.7));
    logo.set({x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
    tile.set_child(logo);
    const tint = new Clutter.ColorizeEffect();
    logo.add_effect(tint);
    tile.connect('style-changed', () => (tint.tint = tile.get_theme_node().get_foreground_color()));
    return tile;
}

/**
 * Menu d'une catégorie, dont la liste défile si elle est longue.
 *
 * @param {Clutter.Actor} source - acteur d'où part le menu
 * @param {number} alignment - position de la flèche, de 0 à 1
 * @param {St.Side} side - côté de la flèche
 * @param {string} name - titre affiché en tête
 * @param {Shell.App[]} apps - applications à lister
 * @param {Function} [launched] - appelée après le choix d'une application
 * @returns {PopupMenu.PopupMenu} le menu, à ajouter à l'interface
 */
export function appsMenu(source, alignment, side, name, apps, launched = () => {}) {
    const menu = new PopupMenu.PopupMenu(source, alignment, side);
    menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem(name));
    const section = new PopupMenu.PopupMenuSection();
    const addApp = app => {
        const item = new PopupMenu.PopupBaseMenuItem();
        item.add_child(appIcon(app, 24));
        item.add_child(new St.Label({text: app.get_name(), y_align: Clutter.ActorAlign.CENTER}));
        item.connect('activate', () => {
            menu.close();
            launched();
            app.activate();
        });
        section.addMenuItem(item);
    };
    // Charger les icônes à la première ouverture seulement : c'est le plus long.
    const open = menu.open;
    menu.open = function (...args) {
        if (section.isEmpty())
            apps.forEach(addApp);
        open.apply(this, args);
    };
    menu.box.add_child(new St.ScrollView({
        style_class: 'cde-drawer-scroll',
        hscrollbar_policy: St.PolicyType.NEVER,
        child: section.actor,
    }));
    return menu;
}
