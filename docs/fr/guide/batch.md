# Plusieurs conversions

Convertissez plusieurs enquêtes à la fois, sans jamais relire deux fois le même fichier.

`--cache-dir DOSSIER` garde chaque document lu sous l'empreinte BLAKE3 des
octets d'entrée, des paramètres de lecture, des limites et de la version de
ddi2sdmx. Tant que l'entrée ne change pas, une conversion saute la lecture,
qui en est l'essentiel du temps : pour la série de démonstration de 66 Mo,
0,2 s au lieu de 1,8 s (0,8 s avec le lecteur Rust), quels que soient les
dimensions, le format ou les autres langues choisis. La première langue est un
paramètre de lecture : la changer relit le fichier. Les documents en cache
sont reconstruits uniquement par les constructeurs du modèle : un cache
falsifié ne peut donc pas exécuter de code.

`ddi2sdmx batch a.toml b.toml c.toml --cache-dir cache --workers 4` lance une
conversion par configuration en parallèle, affiche une ligne par
configuration dans l'ordre donné, et sort avec le code 1 si l'une a échoué
(les autres tournent quand même). Quand le GIL est désactivé, ce sont des
fils, sinon des processus (`--executor` choisit) ; la première ligne dit
lesquels, par exemple `3 conversions (auto: processes).` Sur un Python sans
GIL (3.14t, 3.15t), lxml réactive le GIL à son chargement, parce qu'il n'a pas
encore déclaré pouvoir s'en passer : ce sont donc des processus, sauf si vous
forcez la désactivation du GIL avec `python -X gil=0`, à vos risques. ddi2sdmx
s'installe et tourne sur un Python sans GIL ; installez-y `ddi2sdmx` et
`ddi2sdmx-core` sans l'extra `fast`, dont orjson n'a pas de version sans GIL.
