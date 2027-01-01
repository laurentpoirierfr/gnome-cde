// Tiroirs du panneau, dans l'ordre d'affichage ; leur nom est traduit à l'emploi. Une application va dans le
// premier qui reconnaît l'une de ses catégories freedesktop ; le dernier
// recueille les autres.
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
