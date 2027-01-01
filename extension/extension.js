import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

// GNOME Shell charge lui-même stylesheet-dark.css ou stylesheet-light.css et
// suit les changements de mode : l'extension n'a rien d'autre à faire.
export default class GnomeCde extends Extension {
    enable() {}

    disable() {}
}
