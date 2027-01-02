#!/usr/bin/env bash
# Affiche les seize couleurs et un extrait de texte, pour juger la palette d'un terminal.
printf '\e]0;Terminal\a'
names=(noir rouge vert jaune bleu magenta cyan blanc)
for i in "${!names[@]}"; do
    printf '\e[3%sm%-9s\e[9%sm%-9s\e[0m \e[4%sm    \e[10%sm    \e[0m\n' "$i" "${names[i]}" "$i" "${names[i]}" "$i" "$i"
done
printf '\n\e[1;32mcamille\e[0m:\e[1;34m~/Projets\e[0m$ git diff \e[90m# commentaire\e[0m\n'
printf '\e[1mdiff --git a/style.css\e[0m\n\e[36m@@ -1,2 +1,2 @@\e[0m\n\e[31m- color: white;\e[0m\n\e[32m+ color: black;\e[0m\n'
printf '\e[33mattention\e[0m : deux fichiers modifiés\n\e[7m sélection \e[0m\n'
sleep 60
