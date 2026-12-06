# Security policy / Politique de sécurité

## English

<!-- --8<-- [start:en] -->

`ddi2sdmx` reads XML files that may come from anywhere. It refuses a file whose
DOCTYPE declares entities, parses the rest with entity expansion, network access
and huge-tree support turned off, and fails on malformed XML instead of
guessing. Input size and object counts are capped, and
`--sandbox` parses in a separate process capped in memory and CPU time that
cannot write to files (see `docs/en/guide/untrusted-files.md`).

If you find a security problem, please **do not open a public issue**. Report it
privately through GitHub: on the repository page, open **Security → Report a
vulnerability**. You will get an answer within 10 working days.

Only the latest release receives security fixes.

<!-- --8<-- [end:en] -->

---

## Français

<!-- --8<-- [start:fr] -->

`ddi2sdmx` lit des fichiers XML de toute provenance. Il refuse un fichier dont
le DOCTYPE déclare des entités, analyse les autres sans expansion d'entités,
sans accès réseau et sans arbres géants, et échoue sur du XML mal formé au lieu
de deviner. La taille et le nombre d'objets lus sont
limités, et `--sandbox` analyse dans un processus séparé, limité en mémoire et en
temps de calcul, qui ne peut écrire dans aucun fichier (voir `docs/fr/guide/untrusted-files.md`).

Si vous trouvez un problème de sécurité, **n'ouvrez pas de ticket public**.
Signalez-le en privé par GitHub : sur la page du dépôt, ouvrez **Security →
Report a vulnerability**. Vous recevrez une réponse dans les 10 jours ouvrables.

Seule la dernière version reçoit des correctifs de sécurité.

<!-- --8<-- [end:fr] -->
