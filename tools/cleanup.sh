# À sourcer : efface le HOME jetable $home, montages FUSE compris.
cleanup() {
    # Le portail de documents monte un système FUSE dans le HOME jetable.
    for mount in "$home/run/doc" "$home/run/gvfs"; do
        fusermount3 -uz "$mount" 2>/dev/null || true
    done
    for _ in 1 2 3 4 5; do
        rm -rf --one-file-system "$home" 2>/dev/null || true
        sleep 0.3 # un service qui s'arrête peut encore y recréer un fichier
        [ -e "$home" ] || return 0
    done
    echo "dossier temporaire à retirer : $home" >&2
}
